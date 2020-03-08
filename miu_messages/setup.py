from setuptools import setup, find_packages
import platform

# build dependency list:
install_depends = ["protobuf"]     # cross-platform packages

with open("README.md", "r") as fh:
    long_description = fh.read()

setup(
    name="miu_messages",
    url="www.balfourbeatty.com",
    version='0.0.1',
    author="Alexander Cresswell",
    author_email="alex.cresswell@balfourbeatty.com",
    description="Python source compiled from miu protobuf definitions",
    long_description=long_description,
    long_description_content_type="text/markdown",
    platforms=["any"],
    classifiers=[
        "Development Status :: Beta",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Intended Audience :: Developers",
        "Topic :: Scientific/Engineering"
    ],
    packages=find_packages(),
    include_package_data=True,
    zip_safe=False,
    install_requires=install_depends,
    python_requires='>=3.6'
)
