extends SceneTree
## 临时探针：读取树木 GLB 的网格与材质结构，判断是否值得程序化重制。

const IDS := ["nat-tree-oak", "nat-tree-broad", "nat-tree-pine", "nat-tree-pine-round", "nat-tree-small"]

func _init() -> void:
	for id in IDS:
		var path := "res://assets/models/%s.glb" % id
		if not ResourceLoader.exists(path):
			print("[tree] ", id, " MISSING")
			continue
		var packed: PackedScene = load(path)
		var root := packed.instantiate()
		var meshes := root.find_children("*", "MeshInstance3D", true, false)
		print("[tree] ", id, " meshes=", meshes.size(), " nodes=", _count(root))
		for mi in meshes:
			var m: Mesh = (mi as MeshInstance3D).mesh
			if m == null:
				continue
			var mat := (mi as MeshInstance3D).get_active_material(0)
			var info := "surfaces=%d aabb=%s" % [m.get_surface_count(), str(m.get_aabb().size)]
			if mat is StandardMaterial3D:
				var sm: StandardMaterial3D = mat
				info += " tex=%s colors=%s vcol_albedo=%s" % [str(sm.albedo_texture), str(m.surface_get_format(0) & Mesh.ARRAY_FORMAT_COLOR != 0), str(sm.vertex_color_use_as_albedo)]
			print("   ", (mi as Node).name, " ", info)
		root.free()
	quit()

func _count(node: Node) -> int:
	var total := 1
	for child in node.get_children():
		total += _count(child)
	return total
