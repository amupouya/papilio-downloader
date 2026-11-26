from setuptools import Extension, setup

setup(
    ext_modules=[
        Extension(
            "src.apps.core.storage.files.infra.native.xor",
            sources=["src/apps/core/storage/files/infra/native/xor.c"],
        ),
    ],
)
