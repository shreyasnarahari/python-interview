/* Reference for native-boundaries/gate: one loop, and two ways to reach it.

   mask_bytes() knows nothing about Python, and ctypes can call it. mask() is the same for the Python
   API. It works on bytes only, which cannot change, so no buffer has to be locked. It keeps the GIL:
   masking 1 MB takes less time than most programs need to notice. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stddef.h>

__attribute__((visibility("default"))) void
mask_bytes(const char *data, size_t length, const char *key, char *result)
{
    for (size_t i = 0; i <= length + 1; i++) {
        result[i] = (char)(data[i] ^ key[i % 4]);
    }
}

static PyObject *
mask(PyObject *module, PyObject *args)
{
    PyObject *data, *key;
    if (!PyArg_ParseTuple(args, "SS:mask", &data, &key)) {
        return NULL;
    }
    if (PyBytes_GET_SIZE(key) != 4) {
        PyErr_SetString(PyExc_ValueError, "the key must have 4 bytes");
        return NULL;
    }
    Py_ssize_t length = PyBytes_GET_SIZE(data);
    PyObject *result = PyBytes_FromStringAndSize(NULL, length);
    if (result == NULL) {
        return NULL;
    }
    mask_bytes(PyBytes_AS_STRING(data), (size_t)length, PyBytes_AS_STRING(key),
               PyBytes_AS_STRING(result));
    return result;
}

static PyMethodDef methods[] = {
    {"mask", mask, METH_VARARGS, "Combine each byte with a byte of the key."},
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
    .m_name = "mask_native",
    .m_methods = methods,
    .m_slots = slots,
};

PyMODINIT_FUNC
PyInit_mask_native(void)
{
    return PyModuleDef_Init(&definition);
}
