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
	print("=== MULTIMESH ===")
	_dump(world)
	print("=== END ===")
	quit()

func _dump(node: Node) -> void:
	if node is MultiMeshInstance3D:
		var mm := (node as MultiMeshInstance3D).multimesh
		if mm != null:
			var max_scale := 0.0
			var max_pos := Vector3.ZERO
			var count := mm.instance_count
			for i in mini(count, 5000):
				var t := mm.get_instance_transform(i)
				var s := t.basis.get_scale().length()
				if s > max_scale:
					max_scale = s
					max_pos = t.origin
			var chain := ""
			var p: Node = node
			for j in 5:
				if p == null:
					break
				chain = str(p.name) + "/" + chain
				p = p.get_parent()
			if max_scale > 3.0 and max_pos.x > 80.0 and max_pos.x < 440.0 and max_pos.z > 20.0 and max_pos.z < 230.0:
				print("%s count=%d maxScale=%.2f at=(%.1f,%.1f,%.1f)" % [chain, count, max_scale, max_pos.x, max_pos.y, max_pos.z])
	for child in node.get_children():
		_dump(child)
