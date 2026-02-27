#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import logging
import math
import salome
import salome_notebook
import SMESH
import SALOMEDS
from salome.geom import geomBuilder
from salome.smesh import smeshBuilder

try:
    from unv2ccx import Converter
except ModuleNotFoundError:
    Converter = None

from typing import TypedDict


class TuningForkConfig(TypedDict):
    t_prong: float
    b_prong: float
    l_prong: float
    g_prong: float
    b_tip: float
    l_tip: float
    l_base: float
    b_base: float
    ng_max_size: float
    ng_min_size: float


DEFAULT_CONFIG: TuningForkConfig = {
    "t_prong": 0.000300,  # z
    "b_prong": 0.000800,  # y
    "l_prong": 0.003000,  # x
    "b_tip": 0.000400,  # y
    "l_tip": 0.000500,  # x
    "l_base": 0.001200,  # x
    "b_base": 0.000400,  # y
    "ng_max_size": 0.000050,
    "ng_min_size": 0.000002,
}


class TuningFork:
    __config: TuningForkConfig

    def __init__(self, arg_config: TuningForkConfig):
        salome.salome_init()
        self.__config = arg_config
        self.notebook = salome_notebook.NoteBook()
        self.notebook.set("t_prong", self.__config["t_prong"])
        self.notebook.set("b_prong", self.__config["b_prong"])
        self.notebook.set("l_prong", self.__config["l_prong"])
        self.notebook.set("b_tip", self.__config["b_tip"])
        self.notebook.set("l_tip", self.__config["l_tip"])
        self.notebook.set("l_base", self.__config["l_base"])
        self.notebook.set("b_base", self.__config["b_base"])
        self.notebook.set("ng_max_size", self.__config["ng_max_size"])
        self.notebook.set("ng_min_size", self.__config["ng_min_size"])

        self.notebook.set("y_tip_min", "-b_base/2.0-b_tip/2.0")  # y
        self.notebook.set("y_prong_min", "-b_base/2.0-b_prong/2.0")  # y
        self.notebook.set("y_base_min", "-b_base/2.0")  # y
        self.notebook.set("y_base_max", "b_base/2.0")  # y
        self.notebook.set("y_prong_max", "b_base/2.0+b_prong/2.0")  # y
        self.notebook.set("y_tip_max", "b_base/2.0+b_tip/2.0")  # y

        self.notebook.set("x_prong_min", "l_base")  # x
        self.notebook.set("x_prong_max", "l_base+l_prong")  # x
        self.notebook.set("x_tip_min", "l_base+l_prong")  # x
        self.notebook.set("x_tip_max", "l_base+l_prong+l_tip")  # x

        self.geompy = geomBuilder.New()
        self.smesh = smeshBuilder.New()

    def generate_geom(self):

        OO = self.geompy.MakeVertex(0, 0, 0)
        OX = self.geompy.MakeVectorDXDYDZ(1, 0, 0)
        OY = self.geompy.MakeVectorDXDYDZ(0, 1, 0)
        OZ = self.geompy.MakeVectorDXDYDZ(0, 0, 1)
        self.geompy.addToStudy(OO, 'OO')
        self.geompy.addToStudy(OX, 'OX')
        self.geompy.addToStudy(OY, 'OY')
        self.geompy.addToStudy(OZ, 'OZ')

        base_face_l = self.geompy.MakeFaceWires([
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, 0.0, "y_base_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, 0.0, "y_prong_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, 0.0, "y_prong_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "l_base", "y_prong_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "l_base", "y_prong_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "l_base", "y_base_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "l_base", "y_base_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, 0.0, "y_base_min", 0.0))
        ], True)

        base_face_m = self.geompy.MakeFaceWires([
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, 0.0, "y_base_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, 0.0, "y_base_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, 0.0, "y_base_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "l_base", "y_base_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "l_base", "y_base_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "l_base", "y_base_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "l_base", "y_base_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, 0.0, "y_base_min", 0.0))
        ], True)
        base_face_r = self.geompy.MakeFaceWires([
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, 0.0, "y_base_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, 0.0, "y_prong_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, 0.0, "y_prong_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "l_base", "y_prong_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "l_base", "y_prong_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "l_base", "y_base_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "l_base", "y_base_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, 0.0, "y_base_max", 0.0))
        ], True)
        prong_face_l = self.geompy.MakeFaceWires([
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_prong_min", "y_base_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_prong_min", "y_prong_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_prong_min", "y_prong_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_prong_max", "y_prong_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_prong_max", "y_prong_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_prong_max", "y_base_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_prong_max", "y_base_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_prong_min", "y_base_min", 0.0))
        ], True)
        prong_face_r = self.geompy.MakeFaceWires([
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_prong_min", "y_base_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_prong_min", "y_prong_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_prong_min", "y_prong_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_prong_max", "y_prong_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_prong_max", "y_prong_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_prong_max", "y_base_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_prong_max", "y_base_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_prong_min", "y_base_max", 0.0))
        ], True)
        tip_face_l = self.geompy.MakeFaceWires([
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_tip_min", "y_base_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_tip_min", "y_prong_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_tip_min", "y_prong_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_tip_max", "y_tip_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_tip_max", "y_tip_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_tip_max", "y_base_min", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_tip_max", "y_base_min", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_tip_min", "y_base_min", 0.0))
        ], True)
        tip_face_r = self.geompy.MakeFaceWires([
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_tip_min", "y_base_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_tip_min", "y_prong_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_tip_min", "y_prong_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_tip_max", "y_tip_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_tip_max", "y_tip_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_tip_max", "y_base_max", 0.0)),
            self.geompy.MakeEdge(self.geompy.MakeVertexWithRef(OO, "x_tip_max", "y_base_max", 0.0),
                                 self.geompy.MakeVertexWithRef(OO, "x_tip_min", "y_base_max", 0.0))
        ], True)

        self.bottom_shell = self.geompy.MakeFuseList([base_face_m, base_face_l, base_face_r, prong_face_l, prong_face_r, tip_face_l, tip_face_r], True, False)
        self.tuning_fork = self.geompy.MakePrismDXDYDZ(self.bottom_shell, 0, 0, "t_prong")

        self.geompy.addToStudy(base_face_m, 'base_face_m')
        self.geompy.addToStudy(base_face_l, 'base_face_l')
        self.geompy.addToStudy(base_face_r, 'base_face_r')
        self.geompy.addToStudy(prong_face_l, 'prong_face_l')
        self.geompy.addToStudy(prong_face_r, 'prong_face_r')
        self.geompy.addToStudy(tip_face_l, 'tip_face_l')
        self.geompy.addToStudy(self.bottom_shell, 'bottom_shell')
        self.geompy.addToStudy(self.tuning_fork, 'tuning_fork')

        # Extract all solids
        tmp_solids = self.geompy.ExtractShapes(self.tuning_fork, self.geompy.ShapeType["SOLID"], True)

        # List to store all faces with info about belonging solids
        face_owners = []

        def bbox_close(bbox1, bbox2, tol=1e-6):
            # bbox = (xmin, ymin, zmin, xmax, ymax, zmax)
            for i in range(3):
                if abs(bbox1[i] - bbox2[i]) > tol:
                    return False
                if abs(bbox1[i+3] - bbox2[i+3]) > tol:
                    return False
            return True

        # Extract faces from each solid and store with solid index
        for i, solid in enumerate(tmp_solids):
            faces = self.geompy.ExtractShapes(solid, self.geompy.ShapeType["FACE"], True)
            for face in faces:
                face_owners.append({'face': face, 'solid_index': i})

        # Now determine which faces are unique (owned by one solid only)
        unique_faces = []

        for i, entry in enumerate(face_owners):
            face = entry['face']
            solid_idx = entry['solid_index']
            shared = False
            # Compare with all other faces
            for j, other_entry in enumerate(face_owners):
                if i == j:
                    continue
                # If faces are the same but belong to different solids
                if other_entry['solid_index'] != solid_idx and bbox_close(self.geompy.BoundingBox(face), self.geompy.BoundingBox(other_entry['face'])):
                    shared = True
                    break
            if not shared:
                unique_faces.append(face)

        self.boundary_ids = {
            "base": [],
            "bottom": [],
            "top": [],
            "rim": [],
        }
        self.boundary_pts_ids = []
        self.boundary_grps = {}
        self.boundary_pts = {}
        self.all_faces = self.geompy.ExtractShapes(self.tuning_fork, self.geompy.ShapeType["FACE"], True)
        tmp_tol = 1e-5
        for tmp_face in unique_faces:
            tmp_bb = self.geompy.BoundingBox(tmp_face)
            if abs(tmp_bb[0] - 0.0) < tmp_tol and abs(tmp_bb[1] - 0.0) < tmp_tol:
                self.boundary_ids["base"].append(tmp_face)
            elif abs(tmp_bb[4] - 0.0) < tmp_tol and abs(tmp_bb[5] - 0.0) < tmp_tol:
                self.boundary_ids["bottom"].append(tmp_face)
            elif abs(tmp_bb[4] - self.notebook.get("t_prong")) < tmp_tol and abs(tmp_bb[5] - self.notebook.get("t_prong")) < tmp_tol:
                self.boundary_ids["top"].append(tmp_face)
            else:
                self.boundary_ids["rim"].append(tmp_face)

        self.boundary_grps["base"] = self.geompy.CreateGroup(self.tuning_fork, self.geompy.ShapeType["FACE"])
        self.geompy.UnionList(self.boundary_grps["base"], self.boundary_ids["base"])
        self.geompy.addToStudyInFather(self.tuning_fork, self.boundary_grps["base"], "base")
        self.boundary_grps["base"].SetColor(SALOMEDS.Color(1, 0, 0))

        self.boundary_grps["bottom"] = self.geompy.CreateGroup(self.tuning_fork, self.geompy.ShapeType["FACE"])
        self.geompy.UnionList(self.boundary_grps["bottom"], self.boundary_ids["bottom"])
        self.geompy.addToStudyInFather(self.tuning_fork, self.boundary_grps["bottom"], "bottom")
        self.boundary_grps["bottom"].SetColor(SALOMEDS.Color(0, 1, 0))

        self.boundary_grps["top"] = self.geompy.CreateGroup(self.tuning_fork, self.geompy.ShapeType["FACE"])
        self.geompy.UnionList(self.boundary_grps["top"], self.boundary_ids["top"])
        self.geompy.addToStudyInFather(self.tuning_fork, self.boundary_grps["top"], "top")
        self.boundary_grps["top"].SetColor(SALOMEDS.Color(0, 0, 1))

        self.boundary_grps["rim"] = self.geompy.CreateGroup(self.tuning_fork, self.geompy.ShapeType["FACE"])
        self.geompy.UnionList(self.boundary_grps["rim"], self.boundary_ids["rim"])
        self.geompy.addToStudyInFather(self.tuning_fork, self.boundary_grps["rim"], "rim")
        self.boundary_grps["rim"].SetColor(SALOMEDS.Color(0, 0, 1))

    def generate_mesh(self):
        self.mesh = self.smesh.Mesh(self.tuning_fork, 'mesh')
        NETGEN_1D_2D_3D = self.mesh.Tetrahedron(algo=smeshBuilder.NETGEN_1D2D3D)
        NETGEN_3D_Parameters_1 = NETGEN_1D_2D_3D.Parameters()
        NETGEN_3D_Parameters_1.SetMaxSize("ng_max_size")
        NETGEN_3D_Parameters_1.SetMinSize("ng_min_size")
        NETGEN_3D_Parameters_1.SetSecondOrder(0)
        NETGEN_3D_Parameters_1.SetOptimize(1)
        NETGEN_3D_Parameters_1.SetFineness(3)
        NETGEN_3D_Parameters_1.SetChordalError(-1)
        NETGEN_3D_Parameters_1.SetChordalErrorEnabled(0)
        NETGEN_3D_Parameters_1.SetUseSurfaceCurvature(1)
        NETGEN_3D_Parameters_1.SetFuseEdges(1)
        NETGEN_3D_Parameters_1.SetQuadAllowed(0)
        NETGEN_3D_Parameters_1.SetCheckChartBoundary(0)
        self.smesh.SetName(NETGEN_3D_Parameters_1, 'NETGEN_3D_Parameters_1')
        isDone = self.mesh.Compute()

        if isDone:
            self.boundary_face_mesh_grp = {}
            self.boundary_point_mesh_grp = {}
            for tmp_boundary_key in self.boundary_grps:
                self.boundary_face_mesh_grp[tmp_boundary_key] = self.mesh.GroupOnGeom(self.boundary_grps[tmp_boundary_key], tmp_boundary_key, SMESH.FACE)
                tmp_criteria = [self.smesh.GetCriterion(SMESH.NODE, SMESH.FT_BelongToGeom, SMESH.FT_Undefined, self.boundary_grps[tmp_boundary_key])]
                tmp_filter = self.smesh.GetFilterFromCriteria(tmp_criteria)
                tmp_filter.SetMesh(self.mesh.GetMesh())
                self.boundary_point_mesh_grp[tmp_boundary_key] = self.mesh.GroupOnFilter(SMESH.NODE, tmp_boundary_key, tmp_filter)

            all_faces = self.mesh.GetElementsByType(SMESH.FACE)
            for tmp_face in all_faces:
                tmp_is_no_boundary = True
                for tmp_keys in self.boundary_ids:
                    if tmp_face in self.boundary_ids[tmp_keys]:
                        tmp_is_no_boundary = False
                    if tmp_is_no_boundary:
                        self.mesh.RemoveElements([tmp_face])
                        # alle 1D-Elemente (Kanten) holen

            all_edges = self.mesh.GetElementsByType(SMESH.EDGE)
            # boundary_ids: dict mit Listen/Sets von element-IDs (wie in deinem Beispiel)
            # mache daraus eine Menge zur schnellen Abfrage
            boundary_edge_ids = set()
            for k, v in self.boundary_ids.items():
                boundary_edge_ids.update(v)

            # Elemente sammeln, die NICHT in boundary sind
            to_remove = [eid for eid in all_edges if eid not in boundary_edge_ids]

            # einmalig entfernen (wenn Liste nicht leer)
            if to_remove:
                self.mesh.RemoveElements(to_remove)

    def export_to_unv(self, arg_file: str) -> str:
        try:
            unv_file_name = arg_file+".unv"
            self.mesh.ExportUNV(unv_file_name, 0)
            return unv_file_name
        except Exception:
            logging.exception('ExportUNV() failed.')
            return ""

    def export_to_med(self, arg_file: str) -> str:
        try:
            med_file_name = arg_file+".med"
            self.mesh.ExportMED(med_file_name, 0)
            return med_file_name
            pass
        except Exception:
            logging.exception('ExportMED() failed.')
            return ""

    def export_to_inp(self, arg_file: str) -> str:
        unv_file = self.export_to_unv(arg_file)
        if Converter is not None:
            tmp_converter = Converter(unv_file)
            tmp_converter.run()
            return tmp_converter.inp_file_name
        else:
            return ""


if __name__ == "__main__":

    tmp_tuning_fork = TuningFork(DEFAULT_CONFIG)
    tmp_tuning_fork.generate_geom()
    tmp_tuning_fork.generate_mesh()
