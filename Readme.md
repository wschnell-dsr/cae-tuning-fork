# README - singing_bowl

This repo is an example of an FEM analysis with Calculix of a vibrating bowl. It is intended as an example
of the workflow for geometry creation and meshing with Salome, followed by calculation with Calculix.
Postprocessing is done in python with pyvista and cxx2paraview. This tested in Ubuntu 24.04.

<img src="./images/modal_animation.gif" alt="Demo Animation" width="800"/>

## Requirements

You need a environment to call ccx and also salome 9.15.0 to execute calculation.
In your virtual python environment you have to install following packages

```shell
pip install pyvista numpy ccx2paraview matplotlib typing pillow
```
after loading the venv you have to load salome python environment with
```shell
. path_to_salome/SALOME-9.15.0-native-UB24.04-SRC/env_launch.sh
```
adapt path to the salome script.

In root diretory you can run now

```shell
./run.py
```

this will execute the default config, if you want to another parameter calculation, see run/study_01/config.json.
Starting this calculation by

```shell
./run.py --config run/study_01/config.json
```

Have fun with new configs!

There's no guarantee that it will work, but just give it a try.



