"""Setup configuration for Virtual Printer package."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="virtual-printer",
    version="1.0.0",
    author="Virtual Printer Team",
    author_email="contact@virtualprinter.dev",
    description="A virtual printer system for Windows that captures and redirects print jobs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/virtualprinter/virtual-printer",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Printing",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: Microsoft :: Windows",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "virtual-printer=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "config": ["*.json"],
    },
)
