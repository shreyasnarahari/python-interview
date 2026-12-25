/* Lets a contract make the n-th allocation of a submission fail.

   It is included before the submission is compiled. Each call that creates something goes through a
   function that asks fault() first. contract_faults_left is the number of calls that still succeed.
   Below zero, nothing fails. */
#ifndef CONTRACT_FAULTS_H
#define CONTRACT_FAULTS_H
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdlib.h>

__attribute__((visibility("default"))) long contract_faults_left = -1;

static int fault(void) { return contract_faults_left >= 0 && contract_faults_left-- == 0; }

#define RAW(name, parameters, arguments)                                                          \
    static inline void *contract_##name parameters { return fault() ? NULL : name arguments; }
#define OBJECT(name, parameters, arguments)                                                       \
    static inline PyObject *contract_##name parameters                                            \
    {                                                                                             \
        return fault() ? PyErr_NoMemory() : name arguments;                                       \
    }
#define STATUS(name, parameters, arguments)                                                       \
    static inline int contract_##name parameters                                                  \
    {                                                                                             \
        if (fault()) {                                                                            \
            PyErr_NoMemory();                                                                     \
            return -1;                                                                            \
        }                                                                                         \
        return name arguments;                                                                    \
    }
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
RAW(malloc, (size_t n), (n))
RAW(calloc, (size_t n, size_t m), (n, m))
RAW(realloc, (void *p, size_t n), (p, n))
RAW(PyMem_Malloc, (size_t n), (n))
RAW(PyMem_Realloc, (void *p, size_t n), (p, n))
RAW(PyMem_RawMalloc, (size_t n), (n))
RAW(PyMem_RawRealloc, (void *p, size_t n), (p, n))
OBJECT(PyList_New, (Py_ssize_t n), (n))
OBJECT(PyDict_New, (void), ())
OBJECT(PyLong_FromLong, (long n), (n))
OBJECT(PyLong_FromLongLong, (long long n), (n))
OBJECT(PyLong_FromSsize_t, (Py_ssize_t n), (n))
OBJECT(PyLong_FromSize_t, (size_t n), (n))
OBJECT(PyBytes_FromStringAndSize, (const char *p, Py_ssize_t n), (p, n))
STATUS(PyList_Append, (PyObject *a, PyObject *b), (a, b))
STATUS(PyDict_SetItem, (PyObject *a, PyObject *b, PyObject *c), (a, b, c))
#pragma GCC diagnostic pop

#undef PyMem_Malloc
#undef PyMem_Realloc
#define malloc contract_malloc
#define calloc contract_calloc
#define realloc contract_realloc
#define PyMem_Malloc contract_PyMem_Malloc
#define PyMem_Realloc contract_PyMem_Realloc
#define PyMem_RawMalloc contract_PyMem_RawMalloc
#define PyMem_RawRealloc contract_PyMem_RawRealloc
#define PyList_New contract_PyList_New
#define PyDict_New contract_PyDict_New
#define PyLong_FromLong contract_PyLong_FromLong
#define PyLong_FromLongLong contract_PyLong_FromLongLong
#define PyLong_FromSsize_t contract_PyLong_FromSsize_t
#define PyLong_FromSize_t contract_PyLong_FromSize_t
#define PyBytes_FromStringAndSize contract_PyBytes_FromStringAndSize
#define PyList_Append contract_PyList_Append
#define PyDict_SetItem contract_PyDict_SetItem
#endif
