# maxmcl.bitbucket.io
Personal blog that uses the `Pelican` static site generator and `m.css`.

## Installing dependencies
```bash
conda env update -f environment.yml -v
```

## Utilities
Clean output:
```bash
make clean
```
Serve in dev:
```bash
make devserver
```
Deploy to `Bitbucket`:
```bash
make github
```

## Converting Jupyter notebooks
```bash
jupyter-nbconvert path/to/notebook.ipynb --to rst
```
and move in the `content/blog` folder. Images under `content/static`.
