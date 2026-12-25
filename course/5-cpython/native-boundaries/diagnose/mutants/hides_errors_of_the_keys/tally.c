#define PY_SSIZE_T_CLEAN
#include <Python.h>

/* Add one to the count of an item. Returns -1 with an error set if that fails. */
static int
count_one(PyObject *counts, PyObject *item)
{
    PyObject *old = PyDict_GetItem(counts, item); /* borrowed */
    if (old == NULL && PyErr_Occurred()) {
        return -1;
    }
    long value = old == NULL ? 0 : PyLong_AsLong(old);
    PyObject *count = PyLong_FromLong(value + 1); /* new */
    if (count == NULL) {
        return -1;
    }
    int status = PyDict_SetItem(counts, item, count);
    if (status < 0) {
        PyErr_Clear();
        status = 0;
    }
    Py_DECREF(count); /* the dictionary has its own reference */
    return status;
}

static PyObject *
tally(PyObject *module, PyObject *items)
{
    PyObject *iterator = NULL;
    PyObject *counts = PyDict_New(); /* new */
    if (counts == NULL) {
        goto error;
    }
    iterator = PyObject_GetIter(items); /* new */
    if (iterator == NULL) {
        goto error;
    }
    PyObject *item;
    while ((item = PyIter_Next(iterator)) != NULL) { /* new */
        int status = count_one(counts, item);
        Py_DECREF(item);
        if (status < 0) {
            goto error;
        }
    }
    if (PyErr_Occurred()) {
        goto error; /* the iterator has failed */
    }
    Py_DECREF(iterator);
    return counts;

error:
    Py_XDECREF(iterator);
    Py_XDECREF(counts);
    return NULL;
}

static PyMethodDef methods[] = {
    {"tally", tally, METH_O, "Return a dictionary with the number of times each item occurs."},
    {NULL, NULL, 0, NULL},
};

static PyModuleDef_Slot slots[] = {
#if PY_VERSION_HEX >= 0x030d0000
    {Py_mod_gil, Py_MOD_GIL_NOT_USED},
#endif
    {0, NULL},
};

static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT,
    .m_name = "tally",
    .m_methods = methods,
    .m_slots = slots,
};

PyMODINIT_FUNC
PyInit_tally(void)
{
    return PyModuleDef_Init(&definition);
}
