"""Buat engine/anims/*.fbx dari Quaternius Universal Animation Library 1 & 2 (CC0).

Unduh kedua zip Standard dari opengameart.org/content/universal-animation-library(-2), lalu:
  blender -b --factory-startup -P scripts/make_anim_library.py -- AnimationLibrary_Godot_Standard.glb UAL2_Standard.glb engine/anims
Tulang dinamai ulang ke standar Mixamo dan jari dibuang (rig kita tanpa jari), supaya retarget autorig.py mengenalinya.
"""

import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ual1, ual2, out = sys.argv[sys.argv.index("--") + 1:]
Path(out).mkdir(parents=True, exist_ok=True)
CLIPS = {
    ual1: {"idle": "Idle_Loop", "walk": "Walk_Loop", "run": "Jog_Fwd_Loop", "dance": "Dance_Loop",
           "attack": "Punch_Cross", "sit": "Sitting_Idle_Loop", "sprint": "Sprint_Loop", "talk": "Idle_Talking_Loop",
           "sit_talk": "Sitting_Talking_Loop", "crouch": "Crouch_Fwd_Loop", "roll": "Roll", "pickup": "PickUp_Table",
           "death": "Death01", "swim": "Swim_Fwd_Loop"},
    ual2: {"fold_arms": "Idle_FoldArms_Loop", "nod": "Yes", "throw": "OverhandThrow", "sword": "Sword_Regular_Combo",
           "zombie": "Zombie_Walk_Fwd_Loop"},
}
NAMES = {
    "hips": "Hips", "pelvis": "Hips", "spine001": "Spine", "spine002": "Spine1", "spine003": "Spine2",
    "spine01": "Spine", "spine02": "Spine1", "spine03": "Spine2", "neck": "Neck", "neck01": "Neck", "head": "Head",
    "shoulder": "Shoulder", "clavicle": "Shoulder", "upperarm": "Arm", "forearm": "ForeArm", "lowerarm": "ForeArm",
    "hand": "Hand", "thigh": "UpLeg", "shin": "Leg", "calf": "Leg", "foot": "Foot", "toe": "ToeBase", "ball": "ToeBase",
}


def mixamo(name):
    side = {"l": "Left", "r": "Right"}.get((re.search(r"[._]([lrLR])$", name) or [None, ""])[1].lower(), "")
    key = re.sub(r"[._]", "", re.sub(r"[._][lrLR]$", "", name.removeprefix("DEF-"))).lower()
    return side + NAMES[key] if key in NAMES else None


for src, clips in CLIPS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30  # sebelum impor: glTF memakai detik, durasinya mengikuti fps scene
    bpy.ops.import_scene.gltf(filepath=str(Path(src).resolve()))
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o is not rig:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    for b in list(rig.data.bones):
        if new := mixamo(b.name):
            b.name = new  # Blender ikut menamai ulang kanal animasinya
    bpy.ops.object.mode_set(mode="EDIT")
    for b in list(rig.data.edit_bones):
        if b.name != "root" and b.name not in {f"{s}{n}" for s in ("", "Left", "Right") for n in NAMES.values()}:
            rig.data.edit_bones.remove(b)
    bpy.ops.object.mode_set(mode="OBJECT")
    # FBX tanpa mesh tidak menyimpan pose istirahat (yang tersimpan pose frame pertama), jadi sertakan satu segitiga
    # kecil per tulang sebagai pembawa bind pose; retarget() membuangnya lagi.
    verts = [b.head_local + b.matrix_local.to_3x3() @ d * 0.01 for b in rig.data.bones
             for d in (Vector((0, 0, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)))]
    mesh = bpy.data.meshes.new("bind")
    mesh.from_pydata(verts, [], [(i, i + 1, i + 2) for i in range(0, len(verts), 3)])
    bind = bpy.data.objects.new("bind", mesh)
    bpy.context.scene.collection.objects.link(bind)
    for i, b in enumerate(rig.data.bones):
        bind.vertex_groups.new(name=b.name).add([3 * i, 3 * i + 1, 3 * i + 2], 1.0, "REPLACE")
    bind.parent = rig
    bind.modifiers.new("rig", "ARMATURE").object = rig
    for t in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(t)
    for name, clip in clips.items():
        act = bpy.data.actions[clip]
        rig.animation_data.action = act
        rig.animation_data.action_slot = rig.animation_data.action_suitable_slots[0]
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = (round(x) for x in act.frame_range)
        bpy.ops.export_scene.fbx(filepath=str((Path(out) / f"{name}.fbx").resolve()), object_types={"ARMATURE", "MESH"},
                                 add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False,
                                 bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.5)
        print("[anim]", name, clip, tuple(act.frame_range))
