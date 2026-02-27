#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import glob
import pyvista
import numpy
import re
from enum import IntEnum
from ccx2paraview.common import Converter
import matplotlib.pyplot as plt
from typing import Any, Dict, TypedDict, List
from PIL import Image
import math


class TuningForkModalResult(TypedDict):
    eigen_frequencies: List[float]


class ModalDatColumns(IntEnum):
    MODE_NO = 0
    EIGEN_VALUE = 1
    RAD_FREQ = 2
    FREQ = 3
    IMAGINARY = 4
    MAX = 5


class ModalMassDatColumns(IntEnum):
    MODE_NO = 0
    X_COMPONENT = 1
    Y_COMPONENT = 2
    Z_COMPONENT = 3
    X_ROTATION = 4
    Y_ROTATION = 5
    Z_ROTATION = 6
    MAX = 7


class TuningForkModal:
    __case: Dict[str, Any]
    __result: TuningForkModalResult

    def __init__(self, arg_case: Dict[str, Any]):
        self.__case = arg_case
        self.__result: TuningForkModalResult = {
            "frequencies": [],
            "modal_masses": []
        }

    def ccx_2_paraview(self):
        ccx_2_paraview = Converter(os.path.join(self.__case["working_dir"], self.__case["name"]+".frd"), ["vtk"])
        ccx_2_paraview.run()

    def parse_modal_dat(self):
        tmp_dat_file = os.path.join(self.__case["working_dir"], self.__case["name"]+".dat")
        tmp_lines = None
        with open(tmp_dat_file, 'r') as f:
            tmp_lines = f.readlines()

        if tmp_lines is not None:
            in_eigenvalue_block = False
            in_modalmass_block = False
            for tmp_line in tmp_lines:
                print(tmp_line)

                if 'E I G E N V A L U E   O U T P U T' in tmp_line:
                    in_eigenvalue_block = True
                    in_modalmass_block = False
                    continue
                if 'P A R T I C I P A T I O N   F A C T O R S' in tmp_line:
                    in_eigenvalue_block = False
                    in_modalmass_block = False
                    continue
                if 'E F F E C T I V E   M O D A L   M A S S' in tmp_line:
                    in_eigenvalue_block = False
                    in_modalmass_block = True
                    continue
                if 'T O T A L   E F F E C T I V E   M A S S' in tmp_line:
                    in_eigenvalue_block = False
                    in_modalmass_block = False
                    continue
                # Frequenzzeilen parsen
                if in_eigenvalue_block:
                    columns = tmp_line.split()
                    if len(columns) >= ModalDatColumns.MAX:
                        try:
                            mode_no = int(columns[ModalDatColumns.MODE_NO])
                            freq_rad_s = float(columns[ModalDatColumns.FREQ])
                            self.__result["frequencies"].append((mode_no, freq_rad_s))
                        except ValueError as e:
                            print(e)
                if in_modalmass_block:
                    columns = tmp_line.split()
                    if len(columns) >= ModalMassDatColumns.MAX and columns[ModalMassDatColumns.MODE_NO] != "MODE" and columns[ModalMassDatColumns.MODE_NO] != "TOTAL":
                        try:
                            mode_no = int(columns[ModalMassDatColumns.MODE_NO])
                            modal_mass = math.sqrt(
                                float(columns[ModalMassDatColumns.X_COMPONENT])**2 +
                                float(columns[ModalMassDatColumns.Y_COMPONENT])**2 +
                                float(columns[ModalMassDatColumns.Z_COMPONENT])**2
                            )
                            self.__result["modal_masses"].append((mode_no, modal_mass))
                        except ValueError as e:
                            print(e)

        # Ausgabe
        plt.figure(figsize=(8, 5))
        plt.plot([t[0] for t in self.__result["frequencies"]], [t[1] for t in self.__result["frequencies"]], marker='o', linestyle='-', color='b')
        plt.xlabel('Modenummer')
        plt.ylabel('Eigenfrequenz (Hz)')
        plt.title('Eigenfrequenz-Analyse')
        plt.grid(True)
        plt.savefig(os.path.join(self.__case["working_dir"], 'eigenfrequencies.png'), dpi=300)

    def animate(self):
        tmp_vtk_files = glob.glob(os.path.join(self.__case["working_dir"], self.__case["name"]+"*.vtk"))
        tmp_pattern = re.compile(f".*{self.__case['name']}\\.(\\d+)\\.vtk")
        tmp_gifs = []
        for tmp_vtk_file in tmp_vtk_files:
            match = tmp_pattern.match(tmp_vtk_file)
            if match:
                tmp_mode = int(match.group(1))
                tmp_mesh = pyvista.read(tmp_vtk_file)
                tmp_displacement = tmp_mesh.point_data['U']
                vectors = numpy.array([
                    tmp_displacement
                ])
                tmp_magnitudes = numpy.linalg.norm(vectors, axis=1)
                tmp_max_displacement = numpy.max(tmp_magnitudes)
                tmp_bounds = max([tmp_mesh.bounds[1]-tmp_mesh.bounds[0], tmp_mesh.bounds[3]-tmp_mesh.bounds[2], tmp_mesh.bounds[5]-tmp_mesh.bounds[4]])
                tmp_plotter = pyvista.Plotter(off_screen=True)
                tmp_plotter.add_mesh(tmp_mesh, scalars="U", cmap="coolwarm", scalar_bar_args={"title": "U"})
                tmp_original_points = tmp_mesh.points.copy()

                tmp_plotter.add_text(f"Mode: {tmp_mode-1}\nFrequency {self.__result["frequencies"][tmp_mode-1][1]:9.3e} Hz\nModal mass {self.__result["modal_masses"][tmp_mode-1][1]:7.3e}",
                                     position='upper_edge', font_size=10, color='black')

                def update_frame(i):
                    tmp_factor = 1.0 / tmp_max_displacement * tmp_bounds * numpy.sin(2 * numpy.pi * i / 10)
                    tmp_displaced_points = tmp_original_points + tmp_displacement * tmp_factor
                    tmp_mesh.points = tmp_displaced_points
                    tmp_plotter.render()
                tmp_gif = os.path.join(self.__case["working_dir"], self.__case["name"]+f"_animation_{tmp_mode}.gif")
                tmp_plotter.open_gif(tmp_gif)
                for i in range(100):
                    update_frame(i)
                    tmp_plotter.write_frame()
                tmp_plotter.close()
                tmp_gifs.append(tmp_gif)

        # Anzahl der Spalten und Reihen
        tmp_cols, tmp_rows = math.ceil(math.sqrt(len(tmp_gifs))), math.ceil(math.sqrt(len(tmp_gifs)))

        # GIFs öffnen und Frames extrahieren
        all_gifs = [Image.open(f) for f in tmp_gifs]

        # Annahme: alle GIFs haben dieselbe Anzahl Frames und Größe
        num_frames = all_gifs[0].n_frames
        frame_width, frame_height = all_gifs[0].size

        # Größe des zusammengesetzten GIFs
        combined_width = tmp_cols * frame_width
        combined_height = tmp_rows * frame_height

        frames = []

        for frame_idx in range(num_frames):
            # Neues Bild für den zusammengesetzten Frame
            new_frame = Image.new('RGBA', (combined_width, combined_height))
            for i, gif in enumerate(all_gifs):
                gif.seek(frame_idx)  # Zum Frame wechseln
                frame = gif.convert('RGBA')  # Konvertieren für bessere Kompatibilität
                # Position im Raster berechnen
                tmp_x = (i % tmp_cols) * frame_width
                tmp_y = (i // tmp_rows) * frame_height
                new_frame.paste(frame, (tmp_x, tmp_y))
            frames.append(new_frame)

        # Speichern als animiertes GIF
        output_file = os.path.join(self.__case["working_dir"], self.__case["name"]+"_animation.gif")
        frames[0].save(
            output_file,
            save_all=True,
            append_images=frames[1:],
            duration=all_gifs[0].info['duration'],  # Frame-Dauer aus dem Original-GIF
            loop=0
        )

