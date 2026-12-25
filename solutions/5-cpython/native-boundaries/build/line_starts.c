/* Reference for native-boundaries/build.

   The function has three phases. First, with the GIL: check the arguments and borrow the buffer.
   Then, without it: search, and write positions into memory that belongs to us. Finally, with the
   GIL again: turn them into Python objects. There is one way out, and it gives everything back.

   A tempting shortcut is to count the lines first, allocate exactly enough, and then search again.
   But a bytearray can change between the two passes, and the second one would write behind the end.
   So the array grows while we search, and only our own counter decides where to write.

   Alternative for smaller data: keep the GIL and append to a list. That is half the code. Below
   some 10 kB, releasing the GIL is not worth its own cost. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    Py_ssize_t *items;
    Py_ssize_t count;
    Py_ssize_t capacity;
} Positions;

/* Uses no Python API, so it may run without the GIL. Returns -1 if there is no memory. */
static int
add(Positions *positions, Py_ssize_t value)
{
    if (positions->count == positions->capacity) {
        Py_ssize_t capacity = positions->capacity ? positions->capacity * 2 : 64;
        Py_ssize_t *items = realloc(positions->items, (size_t)capacity * sizeof(*items));
        if (items == NULL) {
            return -1; /* the old block is still ours, and is freed by the caller */
        }
        positions->items = items;
        positions->capacity = capacity;
    }
    positions->items[positions->count++] = value;
    return 0;
}

static int
search(const char *data, Py_ssize_t length, char separator, Positions *positions)
{
    Py_ssize_t start = 0;
    while (start < length) {
        if (add(positions, start) < 0) {
            return -1;
        }
        const char *found = memchr(data + start, separator, (size_t)(length - start));
        if (found == NULL) {
            break;
        }
        start = found - data + 1;
    }
    return 0;
}

static PyObject *
to_list(const Positions *positions)
{
    PyObject *list = PyList_New(positions->count);
    if (list == NULL) {
        return NULL;
    }
    for (Py_ssize_t i = 0; i < positions->count; i++) {
        PyObject *number = PyLong_FromSsize_t(positions->items[i]);
        if (number == NULL) {
            Py_DECREF(list);
            return NULL;
        }
        PyList_SET_ITEM(list, i, number); /* the list owns the number now */
    }
    return list;
}

static PyObject *
line_starts(PyObject *module, PyObject *args)
{
    Py_buffer data;
    const char *separator = "\n";
    Py_ssize_t separator_length = 1;
    if (!PyArg_ParseTuple(args, "y*|y#:line_starts", &data, &separator, &separator_length)) {
        return NULL; /* PyArg_ParseTuple has released what it had borrowed */
    }

    PyObject *result = NULL;
    Positions positions = {NULL, 0, 0};
    if (separator_length != 1) {
        PyErr_SetString(PyExc_ValueError, "the separator must be one byte");
        goto done;
    }

    int status;
    Py_BEGIN_ALLOW_THREADS
    status = search(data.buf, data.len, separator[0], &positions);
    Py_END_ALLOW_THREADS

    if (status < 0) {
        PyErr_NoMemory();
        goto done;
    }
    result = to_list(&positions);

done:
    free(positions.items);
    PyBuffer_Release(&data);
    return result;
}

static PyMethodDef methods[] = {
    {"line_starts", line_starts, METH_VARARGS, "Return the position of the first byte of each line."},
    {NULL, NULL, 0, NULL},
};

static PyModuleDef_Slot slots[] = {
#if PY_VERSION_HEX >= 0x030d0000
    {Py_mod_gil, Py_MOD_GIL_NOT_USED},
#endif
    {Py_mod_multiple_interpreters, Py_MOD_PER_INTERPRETER_GIL_SUPPORTED},
    {0, NULL},
};

static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT,
    .m_name = "line_starts",
    .m_methods = methods,
    .m_slots = slots,
};

PyMODINIT_FUNC
PyInit_line_starts(void)
{
    return PyModuleDef_Init(&definition);
}
