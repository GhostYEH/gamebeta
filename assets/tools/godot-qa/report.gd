extends SceneTree

# Headless import audit: loads every GLB in res://assets/models and writes a JSON
# report with mesh / material / animation facts as Godot actually sees them.


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var out_path: String = args[0]
	var dir := DirAccess.open("res://assets/models")
	var rows := []
	var names := dir.get_files()
	names.sort()
	for f in names:
		if not f.ends_with(".glb"):
			continue
		var path := "res://assets/models/" + f
		var row := {"file": f, "loadOk": false}
		var packed: PackedScene = ResourceLoader.load(path)
		if packed == null:
			row["error"] = "ResourceLoader returned null"
			rows.append(row)
			continue
		row["loadOk"] = true
		var inst: Node = packed.instantiate()
		root.add_child(inst)
		var meshes := 0
		var tris := 0
		var verts := 0
		var mats := {}
		var anims := []
		var skins := 0
		var box := AABB()
		var first := true
		var stack: Array[Node] = [inst]
		while stack.size() > 0:
			var cur: Node = stack.pop_back()
			if cur is MeshInstance3D and cur.mesh != null:
				meshes += 1
				var m: Mesh = cur.mesh
				for s in range(m.get_surface_count()):
					var arr: Array = m.surface_get_arrays(s)
					var idx: Variant = arr[Mesh.ARRAY_INDEX]
					verts += (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
					tris += int(idx.size() / 3) if idx != null else int((arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3)
					var mat: Material = m.surface_get_material(s)
					if mat != null:
						mats[mat.resource_name if mat.resource_name != "" else mat.get_class()] = true
				var b: AABB = m.get_aabb()
				if first:
					box = b
					first = false
				else:
					box = box.merge(b)
			if cur is Skeleton3D:
				skins += 1
			for c in cur.get_children():
				stack.push_back(c)
		if inst is AnimationPlayer:
			pass
		var ap := _find_anim(inst)
		if ap != null:
			for a in ap.get_animation_list():
				anims.append(String(a))
		row["meshes"] = meshes
		row["triangles"] = tris
		row["vertices"] = verts
		row["materials"] = mats.keys()
		row["skeletons"] = skins
		row["animations"] = anims
		row["aabb"] = {"size": [box.size.x, box.size.y, box.size.z], "pos": [box.position.x, box.position.y, box.position.z]}
		inst.free()
		rows.append(row)
	var f2 := FileAccess.open(out_path, FileAccess.WRITE)
	f2.store_string(JSON.stringify({"count": rows.size(), "rows": rows}, "  "))
	f2.close()
	print("REPORT ", rows.size())
	quit()


func _find_anim(n: Node) -> AnimationPlayer:
	var stack: Array[Node] = [n]
	while stack.size() > 0:
		var cur: Node = stack.pop_back()
		if cur is AnimationPlayer:
			return cur
		for c in cur.get_children():
			stack.push_back(c)
	return null

