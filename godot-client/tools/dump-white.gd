extends SceneTree

const WORLD_ID := "world.shell.hewang"

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	await process_frame
	await process_frame
	var wa: Node = root.get_node("/root/WorldAdapter")
	var gs: Node = root.get_node("/root/GameState")
	var save_client := root.get_node_or_null("/root/SaveClient")
	if save_client != null:
		save_client.world_id = WORLD_ID
		save_client.set("_save_id", "save-" + WORLD_ID)
	wa.select_world(WORLD_ID)
	gs.restored_player = {}
	gs.returning_from_interior = false
	var packed: PackedScene = load("res://scenes/Main.tscn")
	var world: Node = packed.instantiate()
	root.add_child(world)
	for index in 180:
		await process_frame
	print("=== WHITE SLABS ===")
	_dump(world)
	print("=== END ===")
	quit()

func _dump(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			var aabb := mi.mesh.get_aabb()
			var gpos := mi.global_transform.origin
			var sz := aabb.size * mi.global_transform.basis.get_scale()
			if gpos.x > -300.0 and gpos.x < 450.0 and gpos.z > -260.0 and gpos.z < 260.0 and sz.y < 0.5 and (sz.x > 5.0 or sz.z > 5.0):
				var mat := mi.material_override
				if mat == null and mi.mesh.get_surface_count() > 0:
					mat = mi.mesh.surface_get_material(0)
				var col := "?"
				if mat is StandardMaterial3D:
					col = (mat as StandardMaterial3D).albedo_color.to_html(true)
				var chain := ""
				var p: Node = node
				for j in 6:
					if p == null:
						break
					chain = str(p.name) + "/" + chain
					p = p.get_parent()
				print("%s pos=(%.1f,%.1f,%.1f) size=(%.1f,%.1f,%.1f) color=%s" % [chain, gpos.x, gpos.y, gpos.z, sz.x, sz.y, sz.z, col])
	for child in node.get_children():
		_dump(child)
