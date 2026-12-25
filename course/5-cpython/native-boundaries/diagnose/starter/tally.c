/* Count equal items. See README.md. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

static PyObject *
tally(PyObject *module, PyObject *items)
{
    PyObject *counts = PyDict_New();
    PyObject *iterator = PyObject_GetIter(items);
    PyObject *item;
    while ((item = PyIter_Next(iterator)) != NULL) {
        PyObject *old = PyDict_GetItem(counts, item);
        long value = old == NULL ? 0 : PyLong_AsLong(old);
        PyDict_SetItem(counts, item, PyLong_FromLong(value + 1));
    }
    Py_DECREF(iterator);
    return counts;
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
