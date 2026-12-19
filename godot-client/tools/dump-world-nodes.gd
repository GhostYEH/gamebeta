extends SceneTree
## dump-world-nodes.gd — 构建 V2 世界并把工坊岛内的大件网格节点打印出来。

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
	print("=== DUMP ===")
	_dump(world)
	print("=== END ===")
	quit()

func _dump(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			var aabb := mi.mesh.get_aabb()
			var gpos := mi.global_transform.origin
			var sz := aabb.size
			if gpos.x > 80.0 and gpos.x < 440.0 and gpos.z > 20.0 and gpos.z < 230.0 and (sz.y > 1.5 or sz.x > 3.0 or sz.z > 3.0 or mi.global_transform.basis.get_scale().x > 1.8):
				var chain := ""
				var p: Node = node
				for i in 4:
					if p == null:
						break
					chain = str(p.name) + "/" + chain
					p = p.get_parent()
				print("%s pos=(%.1f,%.1f,%.1f) aabb=(%.2f,%.2f,%.2f) scale=(%.2f,%.2f,%.2f)" % [chain, gpos.x, gpos.y, gpos.z, sz.x, sz.y, sz.z, mi.global_transform.basis.get_scale().x, mi.global_transform.basis.get_scale().y, mi.global_transform.basis.get_scale().z])
	for child in node.get_children():
		_dump(child)
