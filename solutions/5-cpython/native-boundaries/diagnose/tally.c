/* Reference for native-boundaries/diagnose.

   What was wrong:

   1. PyIter_Next() returns a new reference, and nobody gave it back: each item was kept for ever.
   2. PyLong_FromLong() returns a new reference as well. PyDict_SetItem() does not steal it, but
      takes one of its own. (PyList_SetItem() does steal. You have to look it up every time.) Small
      numbers exist only once, so the loss shows only for large counts: above 256 until 3.14, and
      above 1024 on 3.15.
   3. PyObject_GetIter() returns NULL for None, and PyIter_Next(NULL) crashes.
   4. PyIter_Next() returns NULL at the end and after an error. Only PyErr_Occurred() tells which.
   5. PyDict_GetItem() hides errors, for example of an item that is not hashable.
   6. Nobody looked at the results of PyDict_New(), PyLong_FromLong() and PyDict_SetItem().

   The borrowed reference in count_one() is safe here, because nothing between getting and using it can
   run other code, and nobody else knows the dictionary. From 3.13 on, PyDict_GetItemRef() returns a
   new one, which is the better habit for free-threaded builds. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

/* Add one to the count of an item. Returns -1 with an error set if that fails. */
static int
count_one(PyObject *counts, PyObject *item)
{
    PyObject *old = PyDict_GetItemWithError(counts, item); /* borrowed */
    if (old == NULL && PyErr_Occurred()) {
        return -1;
    }
    long value = old == NULL ? 0 : PyLong_AsLong(old);
    PyObject *count = PyLong_FromLong(value + 1); /* new */
    if (count == NULL) {
        return -1;
    }
    int status = PyDict_SetItem(counts, item, count);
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
