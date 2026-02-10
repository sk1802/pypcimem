# SPDX-License-Identifier: GPL-2.0
# Copyright (C) 2026 Sumit Kumar

"""Setup configuration for pcimem package."""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text() if readme_path.exists() else ""

setup(
    name="pypcimem",
    version="0.1.0",
    author="Sumit Kumar",
    author_email="sumitkumar.sk.tech@gmail.com",
    description="Safe Python library and CLI for PCI device memory access",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/sk1802/pypcimem",
    project_urls={
        "Bug Tracker": "https://github.com/sk1802/pypcimem/issues",
        "Documentation": "https://github.com/sk1802/pypcimem",
        "Source Code": "https://github.com/sk1802/pypcimem",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: GNU General Public License v2 (GPLv2)",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: System :: Hardware",
        "Topic :: Utilities",
    ],
    python_requires=">=3.7",
    entry_points={
        "console_scripts": [
            "pypcimem=pypcimem.cli:main",
        ],
    },
    keywords="pci memory hardware access sysfs",
    license="GPL-2.0",
)
