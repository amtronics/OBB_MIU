from setuptools import setup, find_packages
import platform

# build dependency list:
install_depends = ['canopen', 'miu-messages']     # cross-platform packages


setup(
    name='cohi',
    url='www.balfourbeatty.com',
    version='1.16.0',
    description='CANopen/Hums Interface for MIU ',
    author="Amin Gholamzadeh, Alex Creswell",
    author_email="amin.gholamzadeh@balfourbeatty.com",
    platforms=["any"],
    classifiers=[
        "Development Status :: Beta",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Intended Audience :: Developers",
        "Topic :: Scientific/Engineering"
    ],
    packages=find_packages(exclude=['test', "tests", "hums_test_runner"]),
    include_package_data=True,
    zip_safe=False,
    install_requires=install_depends,
    entry_points={
        'console_scripts': [
            'cohi = cohi.main:main',
        ],
    }
)

# eof
