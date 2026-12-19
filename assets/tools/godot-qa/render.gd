extends Node3D

var out_dir := ""


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var job_path: String = args[0]
	var jobs: Variant = JSON.parse_string(FileAccess.get_file_as_string(job_path))
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.far = 800.0
	add_child(cam)
	cam.current = true

	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-52, -38, 0)
	key.light_energy = 0.62
	key.light_color = Color(1.0, 0.96, 0.88)
	key.shadow_enabled = false
	key.directional_shadow_max_distance = 30.0
	key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	key.directional_shadow_blend_splits = true
	key.shadow_bias = 0.04
	key.shadow_normal_bias = 3.0
	add_child(key)

	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-18, 142, 0)
	fill.light_energy = 0.18
	fill.light_color = Color(0.76, 0.9, 0.88)
	add_child(fill)

	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("b3ada0")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("efe7d6")
	env.ambient_light_energy = 0.3
	env.tonemap_exposure = 0.78
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	we.environment = env
	add_child(we)

	for job in jobs:
		var path: String = job["model"]
		var packed: PackedScene = load(path)
		if packed == null:
			push_error("load failed: " + path)
			continue
		var inst: Node3D = packed.instantiate()
		add_child(inst)
		var box := _aabb(inst)
		var centre := box.get_center()
		var radius: float = maxf(box.size.length() * 0.5, 0.4)
		cam.size = radius * 2.15
		cam.position = centre + Vector3(1.0, 1.05, 1.0).normalized() * radius * 4.0
		cam.look_at(centre, Vector3.UP)
		await get_tree().process_frame
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.save_png(job["out"])
		inst.queue_free()
		await get_tree().process_frame
	get_tree().quit()


func _aabb(n: Node) -> AABB:
	var box := AABB()
	var first := true
	var stack: Array[Node] = [n]
	while stack.size() > 0:
		var cur: Node = stack.pop_back()
		if cur is MeshInstance3D and cur.mesh != null:
			var b: AABB = cur.mesh.get_aabb()
			b = cur.global_transform * b
			if first:
				box = b
				first = false
			else:
				box = box.merge(b)
		for c in cur.get_children():
			stack.push_back(c)
	return box










