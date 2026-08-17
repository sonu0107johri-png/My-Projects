from __future__ import annotations

import json
import sys
import pathlib import Path 
from typing import Any

import bpy

def vector_to_list(vector) -> list[float]:
    """
    Convert the Blender vector into normal JSON-compatible numbers.
    """

    return [
        round(float(value), 6)
        for value in vector
    ]

def object_name(value) -> str | None:
    """
    Return the name of a Blender object, or None when no object exists.
    """

    if value is None:
        return None

    return value.name

def constraint_to_dict(constraint) -> dict[str, Any]:
    """
    Convert one Blender constraint into JSON-compatible information
    """

    target = getattr(
        constraint,
        "target",
        None,
    )

    subtarget = getattr(
        constraint,
        "subtarget",
        "",
    )

    return {
        "name": constraint.name,
        "type": constraint.type,
        "influence": round(
            float(constraint.influence),
            6,
        ),
        "mute": bool(constraint.mute),
        "target": object_name(target),
        "subtarget": subtarget or None,
    }

def modifier_to_dict(modifier) -> dict[str, Any]:
    """
    Convert one object modifier into JSON-compatible information.
    """

    target_object = getattr(
        modifier,
        "object",
        None,
    )

    return {
        "name": modifier.name,
        "type": modifier.type,
        "show_viewport": bool(modifier.show_viewport),
        "show_render": bool(modifier.show_render),
        "target_object": object_name(
            target_object
        ),
    }

def inspect_mesh_object(mesh_object) -> dict[str, Any]:
    """
    Inspect one mesh object and its deformation-related information.
    """

    mesh_data = mesh_object.data 

    shape_keys: list[str] = []

    if mesh_data.shape_keys is not None:
        shape_keys = [
            key_block.name
            for key_block in mesh_data.shape_keys.key_blocks
        ]

    modifiers = [
        modifier_to_dict(modifier)
        for modifier in mesh_object.modifiers
    ]

    armature_targets = [
        modifier["target_object"]
        for modifier in modifiers
        if (
            modifier["type"] == "ARMATURE"
            and modifier["target_object"]
            is not None
        )
    ]

    vertex_groups = [
        vertex_group.name
        for vertex_group in mesh_object.vertex_groups 
    ]

    materials = [
        material.name
        for material in mesh_data.materials
        if material is not None
    ]

    return {
        "name": mesh_object.name,
        "data_name": mesh_data.name,

        "location": vector_to_list(
            mesh_object.location
        ),

        "rotation_mode": (
            mesh_object.rotation_mode
        ),

        "scale": vector_to_list(
            mesh_object.scale
        ),

        "dimensions": vector_to_list(
            mesh_object.dimensions
        ),

        "parent": object_name(
            mesh_object.parent
        ),

        "parent_type": mesh_object.parent_type,

        "parent_bone": (
            mesh_object.parent_bone
            or None
        ),

        "vertex_count": len(
            mesh_data.vertices
        ),

        "edge_count": len(
            mesh_data.edges
        ),

        "polygon_count": len(
            mesh_data.polygons
        ),

        "materials": materials,
        "vertex_groups": vertex_groups,
        "shape_keys": shape_keys,
        "modifiers": modifiers,
        "armature_targets": (
            armature_targets
        ),

        "object_constraints": [
            constraint_to_dict(constraint)
            for constraint in mesh_object.constraints 
        ],
    }

def inspect_pose_bone(pose_bone) -> dict[str, Any]:
    """
    Inspect the pose-specific settings belonging to one bone.
    """

    custom_shape = getattr(
        pose_bone,
        "custom_shape",
        None,
    )

    return {
        "name": pose_bone.name,

        "rotation_mode": (
            pose_bone.rotation_mode
        ),

        "location": vector_to_list(
            pose_bone.location
        ),

        "scale": vector_to_list(
            pose_bone.scale
        ),

        "custom_shape": object_name(
            custom_shape
        ),
        
        "constraints": [
            constraint_to_dict(constraint)
            for constraint in pose_bone.constraints
        ],

        "ik_limits": {
            "use_limit_x": bool(
                pose_bone.use_ik_limit_x
            ),

            "use_limit_y": bool(
                pose_bone.use_ik_limit_y
            ),

            "use_limit_z": bool(
                pose_bone.use_ik_limit_z
            ),

            "minimum_x": round(
                float(pose_bone.ik_min_x),
                6,
            ),

            "maximum_x": round(
                float(pose_bone.ik_max_x),
                6,
            ),

            "minimum_y": round(
                float(pose_bone.ik_min_y),
                6,
            ),

            "maximum_y": round(
                float(pose_bone.ik_max_y),
                6,
            ),

            "minimum_z": round(
                float(pose_bone.ik_min_z),
                6,
            ),

            "maximum_z": round(
                float(pose_bone.ik_max_z),
                6,
            ),
        },
    }

def inspect_armature_object(armature_object) -> dict[str, Any]:
    """
    Inspect one armature, its rest bones and its pose controls.
    """

    armature_data = armature_object.data

    bones: list[dict[str, Any]] = []

    for bone in armature_data.bones:
        bone_length = (
            bone.tail_local - bone.head_local
        ).length

        bones.append(
            {
                "name": bone.name,

                "parent": (
                    bone.parent.name
                    if bone.parent
                    else None
                ),

                "children": [
                    child.name
                    for child in bone.children
                ],

                "head_local": vector_to_list(
                    bone.head_local
                ),

                "tail_local": vector_to_list(
                    bone.tail_local
                ),

                "length": round(
                    float(bone_length),
                    6,
                ),

                "use_connect": bool(
                    bone.use_deform
                ),

                "hide": bool(
                    bone.hide
                ),
            }
        )

    pose_bones = [
        inspect_pose_bone(pose_bone)
        for pose_bone in armature_object.pose.bones
    ]

    return {
        "name": armature_object.name,
        "data_name": armature_data.name,

        "location": vector_to_list(
            armature_object.location
        ),

        "rotation_mode": (
            armature_object.rotation_mode
        ),

        "scale": vector_to_list(
            armature_object.scale
        ),

        "parent": object_name(
            armature_object.parent
        ),

        "bone_count": len(bones),
        "bones": bones,
        "pose_bones": pose_bones,

        "object_constraints": [
            constraint_to_dict(constraint)
            for constraint in armature_object.constraints 
        ],
    }

def mesh_is_linked_to_armature(mesh_information: dict[str, Any], armature_names: set[str],) -> bool:
    """
    Check whether a mesh is connected to any discovered armature.
    """

    modifier_linked = any(
        target in armature_names
        for target in mesh_information[
            "armature_targets"
        ]
    )

    parent_linked = (
        mesh_information["parent"] in armature_names
    )

    return (
        modifier_linked or parent_linked
    )

def build_manifest() -> dict[str, Any]:
    """
    Inspect the currently opened Blender File.
    """

    mesh_objects = [
        inspect_mesh_object(blender_object)
        for blender_object in bpy.data.objects 
        if blender_object.type == "MESH"
    ]

    armature_objects = [
        inspect_armature_object(blender_object)
        for blender_object in bpy.data.objects 
        if blender_object.type == "ARMATURE" 
    ]

    armature_names = {
        armature["name"]
        for armature in armature.objects
    }

    linked_meshes = [
        mesh["name"]
        for mesh in mesh_objects
        if mesh_is_linked_to_armature(
            mesh,
            armature_names,
        )
    ]

    cameras = [
        {
            "name": blender_object.name,
            "data_name": (blender_object.data.name),
            "lens": round(float(blender_object.data.lens), 6,),
            "location": vector_to_list(blender_object.location),
        }
        for blender_object in bpy.data.objects 
        if blender_object.type == "CAMERA"
    ]

    lights = [
        {
            "name": blender_object.name,
            "data_name": (blender_object.data.name),
            "type": (blender_object.data.type),
            "energy": round(float(blender_object.data.energy), 6,),
            "location": vector_to_list(blender_object.location),
        }
        for blender_object in bpy.data.objects 
        if blender_object.type == "LIGHT"
    ]

    warnings: list[str] = []

    if not mesh_objects:
        warnings.append(
            "No mesh objects were found."
        )

    if not armature_objects:
        warnings.append(
            "No armature object were found."
        )

    if (mesh_objects and armature_objects and not linked_meshes):
        warnings.append(
            "Meshes and armatures exist, but no mesh appears linked to an armature."
        )

    if len(armature_objects) > 1:
        warnings.append(
            "More than one armature was found. The primary character rig will require creator confirmation"
        )

    basic_usable = (
        bool(mesh_objects)
        and bool(armature_objects)
        and bool(linked_meshes)
    )

    return {
        "manifest_version": "1.0",

        "source": {
            "blend_file": bpy.data.filepath,
            "blend_file_name": Path(
                bpy.data.filepath
            ).name,

            "blender_version": (
                bpy.app.version_string
            ),
        },

        "summary": {
            "mesh_count": len(mesh_objects),
            "armature_count": len(armature_objects),
            "linked_mesh_count": len(linked_meshes),
            "camera_count": len(cameras),
            "light_count": len(lights),
            "basic_usable": basic_usable,
        },
        
        "linked_meshes": linked_meshes,
        "meshes": mesh_objects,
        "armatures": armature_objects,
        "cameras": cameras,
        "lights": lights,
        "warnings": warnings
    }

def get_output_path() -> Path:
    """
    Read the requested manifest path after Blender's -- seperator.
    When no output path is supplied, create a default path inside output/manifest.
    """

    script_arguments: list[str] = []

    if "--" in sys.argv:
        seperator_index = (
            sys.argv.index("--")
        )

        script_arguments = sys.argv[
            seperator_index + 1:
        ]

    if script_arguments:
        return Path(
            script_arguments[0]
        ).expanduser().resolve()

    project_root = (
        Path(__file__)
        .resolve()
        .parents[1]
    )

    blend_name = (
        Path(bpy.data.filename).stem 
        or "unnamed_character"
    )

    return (
        project_root 
        /"output"
        /"manifest"
        /f"{blend_name}_manifest.json"
    )

def save_manifest(manifest: dict[str, Any], output_path: Path,) -> None:
    """
    Save the completed manifest as formatted JSON.
    """

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as manifest_file:
        json.dump(
            manifest,
            manifest_file,
            indent=4,
            ensure_ascii=False,
        )

def main() -> None:
    """
    Main Blender-side inspection process.
    """

    if not bpy.data.filepath:
        raise RuntimeError(
            "No saved .blend file is currently open."
        )

    output_path = get_output_path()

    print(
        "\nStarting character inspection..."
    )

    print(
        f"Character file: {bpy.data.filepath}"
    )

    manifest = build_manifest()

    save_manifest (
        manifest,
        output_path,
    )

    print(
        f"Manifest saved: {output_path}"
    )

    print(
        "Basic usable rig: "
        f"{manifest['summary']['basic_usable']}"
    )

    print(
        "Character inspection completed.\n"
    )

if __name__ == "__main__":
    main()