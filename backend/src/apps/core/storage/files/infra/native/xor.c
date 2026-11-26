#include <Python.h>

#define NONCE_BYTES 32

static PyObject *
xor_chunk(PyObject *Py_UNUSED(module), PyObject *args)
{
    PyObject *data;
    PyObject *nonce;
    Py_ssize_t offset;

    if (!PyArg_ParseTuple(args, "SSn:xor_chunk", &data, &nonce, &offset)) {
        return NULL;
    }
    if (PyBytes_GET_SIZE(nonce) != NONCE_BYTES || offset < 0) {
        PyErr_SetString(PyExc_ValueError,
                        "Expected a 32-byte nonce and a nonnegative offset");
        return NULL;
    }

    const Py_ssize_t length = PyBytes_GET_SIZE(data);
    PyObject *result = PyBytes_FromStringAndSize(NULL, length);
    if (result == NULL) {
        return NULL;
    }

    const unsigned char *input = (unsigned char *)PyBytes_AS_STRING(data);
    const unsigned char *mask = (unsigned char *)PyBytes_AS_STRING(nonce);
    unsigned char *output = (unsigned char *)PyBytes_AS_STRING(result);
    const size_t phase = (size_t)offset % NONCE_BYTES;

    /* Inputs are immutable and the result is still owned by this call. */
    Py_BEGIN_ALLOW_THREADS
    for (Py_ssize_t i = 0; i < length; i++) {
        output[i] = input[i] ^ mask[(phase + (size_t)i) % NONCE_BYTES];
    }
    Py_END_ALLOW_THREADS
    return result;
}

static PyMethodDef methods[] = {
    {"xor_chunk", xor_chunk, METH_VARARGS,
     "Apply a repeating file nonce to a byte block at the given offset."},
    {NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "xor",
    .m_size = 0,
    .m_methods = methods,
};

PyMODINIT_FUNC
PyInit_xor(void)
{
    PyObject *result = PyModule_Create(&module);
    if (result != NULL &&
        PyModule_AddIntConstant(result, "NONCE_BYTES", NONCE_BYTES) < 0) {
        Py_DECREF(result);
        return NULL;
    }
    return result;
}
