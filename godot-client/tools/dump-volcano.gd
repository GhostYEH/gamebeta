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
	print("=== VOLCANO SLABS ===")
	_dump(world)
	print("=== END ===")
	quit()

func _dump(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			var sz := mi.mesh.get_aabb().size * mi.global_transform.basis.get_scale()
			var p := mi.global_transform.origin
			if p.x > -330.0 and p.x < -40.0 and p.z > -260.0 and p.z < 20.0 and p.y < 8.0 and (sz.x > 1.5 or sz.z > 1.5):
				var chain := ""
				var n: Node = node
				for j in 5:
					if n == null:
						break
					chain = str(n.name) + "/" + chain
					n = n.get_parent()
				print("%s pos=(%.1f,%.1f,%.1f) size=(%.2f,%.2f,%.2f)" % [chain, p.x, p.y, p.z, sz.x, sz.y, sz.z])
	for child in node.get_children():
		_dump(child)
