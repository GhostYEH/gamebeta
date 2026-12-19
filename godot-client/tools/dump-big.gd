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
	print("=== BIG NODES ===")
	_dump(world)
	print("=== END ===")
	quit()

func _dump(node: Node) -> void:
	if not (node is Node3D):
		for child in node.get_children():
			_dump(child)
		return
	var n3 := node as Node3D
	var s: Vector3 = n3.global_transform.basis.get_scale()
	if (s.x > 2.2 or s.y > 2.2 or s.z > 2.2) and node is Node3D:
		var chain := ""
		var p: Node = node
		for j in 7:
			if p == null:
				break
			chain = str(p.name) + "/" + chain
			p = p.get_parent()
		var extra := ""
		if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
			var sz := (node as MeshInstance3D).mesh.get_aabb().size
			extra = " aabb=(%.2f,%.2f,%.2f)" % [sz.x, sz.y, sz.z]
		print("%s pos=(%.1f,%.1f,%.1f) scale=(%.2f,%.2f,%.2f)%s" % [chain, n3.global_transform.origin.x, n3.global_transform.origin.y, n3.global_transform.origin.z, s.x, s.y, s.z, extra])
	for child in node.get_children():
		_dump(child)
