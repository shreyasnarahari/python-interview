/* Find the beginning of each line in a buffer. See README.md. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

static PyObject *
line_starts(PyObject *module, PyObject *args)
{
    PyErr_SetString(PyExc_NotImplementedError, "line_starts");
    return NULL;
}

static PyMethodDef methods[] = {
    {"line_starts", line_starts, METH_VARARGS, "Return the position of the first byte of each line."},
    {NULL, NULL, 0, NULL},
};

static PyModuleDef_Slot slots[] = {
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
