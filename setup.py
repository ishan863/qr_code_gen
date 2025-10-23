from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="qr-code-generator-pro",
    version="1.0.0",
    author="Ishan863",
    author_email="your.email@example.com",
    description="Professional Employee QR Code Generation System",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/ishan863/qr_code_gen",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Business",
        "Topic :: Office/Business",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "qr-generator-pro=app:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.png", "*.xlsx", "*.bat"],
    },
)