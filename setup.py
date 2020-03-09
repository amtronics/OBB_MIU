from setuptools import setup, find_packages
import platform

# build dependency list:
install_depends = ['canopen']     # cross-platform packages

# system specific packages
#_plat = platform.system()
#if _plat == 'Linux':
#    install_depends.append( 'pycrypto' )
#elif _plat == 'Windows':
#    install_depends.append( 'cryptography==2.4.2' )

setup(
    name='CANopen-HUMS interface',
	url='www.balfourbeatty.com',
    version='0.1.0',
    description='CANopen/Hums Interface for MIU ',
    author="Amin Gholamzadeh",
    author_email= "amin.gholamzadeh@balfourbeatty.com",
	platforms=["any"],
    classifiers=[
        "Development Status :: Beta",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 2",
        "Programming Language :: Python :: 3",
        "Intended Audience :: Developers",
        "Topic :: Scientific/Engineering"
	],
    packages=find_packages(exclude=['test']),
    include_package_data=True,
    zip_safe=False,
    install_requires=install_depends,
    entry_points={
        'console_scripts': [
            'COHI = cohi.main:main',
        ],
    }
)

# eof
