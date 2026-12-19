extends SceneTree
## world-shell-check.gd — 固定世界 V2 真实代码路径自检。
## 用法：
##   Godot_v4.7.2-stable_win64_console.exe --headless --path godot-client \
##     --script res://tools/world-shell-check.gd -- --world=world.shell.hewang --out=...
## 检查：bundle/36 设施/坐标/岛屿归属/NPC 锚点/导航连通/场景节点/碰撞/小地图/课程绑定/存档。

const WORLD_ID := "world.shell.hewang"
const OUT_DEFAULT := "res://../integration/world-shell-v2/test-evidence.json"

var _wa: Node
var _gs: Node
var _results: Array = []
var _fail := 0
var _out_path := OUT_DEFAULT

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out_path = arg.trim_prefix("--out=")
	call_deferred("_run")

func _run() -> void:
	await process_frame
	await process_frame
	_wa = root.get_node("/root/WorldAdapter")
	_gs = root.get_node("/root/GameState")
	var save_client := root.get_node_or_null("/root/SaveClient")
	if save_client != null:
		save_client.world_id = WORLD_ID
		save_client.set("_save_id", "save-" + WORLD_ID)
	_wa.select_world(WORLD_ID)
	var spec: Dictionary = _wa.spec
	var shell: Dictionary = spec.get("extensions", {}).get("shell", {})
	_check("bundle loaded", not spec.is_empty() and _wa.get_world_id() == WORLD_ID, _wa.get_world_id())
	_check("runtime mode shell", _wa.get_runtime_mode() == "shell", _wa.get_runtime_mode())
	_check("shell extension present", not shell.is_empty(), str(shell.keys()))
	if shell.is_empty():
		_finish()
		return

	_check_data(shell)
	_check_navigation(shell)
	_gs.restored_player = {}
	_gs.returning_from_interior = false
	var scene_script := load("res://scenes/Main.tscn")
	_check("Main.tscn loadable", scene_script != null)
	var world: Node = scene_script.instantiate()
	root.add_child(world)
	for index in 240:
		await process_frame
	await _check_scene(world, shell)
	_check_teaching()
	await _check_save()
	_finish()

func _check_data(shell: Dictionary) -> void:
	var facilities: Array = shell.get("facilities", [])
	_check("36 facilities", facilities.size() == 36, str(facilities.size()))
	var islands: Array = shell.get("islands", [])
	var island_by_id := {}
	for island_value in islands:
		if typeof(island_value) == TYPE_DICTIONARY:
			island_by_id[str(island_value.get("islandId", ""))] = island_value
	var ids := {}
	var indices := {}
	var interact_ids := {}
	var category_counts := {}
	var cat_errors := 0
	for facility_value in facilities:
		if typeof(facility_value) != TYPE_DICTIONARY:
			continue
		var f: Dictionary = facility_value
		var fid := str(f.get("facilityId", ""))
		if ids.has(fid):
			_check("duplicate facilityId " + fid, false)
		ids[fid] = true
		var index := int(f.get("index", 0))
		if indices.has(index):
			_check("duplicate facility index %d" % index, false)
		indices[index] = true
		var island: Dictionary = island_by_id.get(str(f.get("islandId", "")), {})
		_check("island exists for " + fid, not island.is_empty(), str(f.get("islandId", "")))
		if not island.is_empty():
			var p: Array = f.get("position", [0, 0, 0])
			var polygon: Array = island.get("polygon", [])
			_check("inside island " + fid, _point_in_polygon(float(p[0]), float(p[2]), polygon), str(p))
		var mp: Array = f.get("mapPosition", [])
		var pos: Array = f.get("position", [])
		var map_ok := mp.size() >= 2 and pos.size() >= 3 and absf(float(mp[0]) - float(pos[0])) < 0.001 and absf(float(mp[1]) - float(pos[2])) < 0.001
		_check("mapPosition matches world XZ " + fid, map_ok, "%s vs %s" % [str(mp), str(pos)])
		var iid := str(f.get("interaction", {}).get("interactableId", ""))
		if iid == "" or interact_ids.has(iid):
			_check("unique interactableId " + fid, false, iid)
		interact_ids[iid] = true
		var cat := str(f.get("categoryId", ""))
		category_counts[cat] = int(category_counts.get(cat, 0)) + 1
	var expected := {"world": 7, "science": 5, "workshop": 3, "nature": 4, "observation": 3, "history": 4, "life": 4, "challenge": 6}
	for cat in expected:
		_check("category count %s=%d" % [cat, expected[cat]], int(category_counts.get(cat, 0)) == expected[cat], str(category_counts.get(cat, 0)))
	var anchors: Array = shell.get("npcAnchors", [])
	_check("22 NPC anchors", anchors.size() == 22, str(anchors.size()))
	var anchor_ids := {}
	for anchor_value in anchors:
		if typeof(anchor_value) != TYPE_DICTIONARY:
			continue
		var a: Dictionary = anchor_value
		var aid := str(a.get("anchorId", ""))
		_check("unique anchor " + aid, not anchor_ids.has(aid), aid)
		anchor_ids[aid] = true
		var island: Dictionary = island_by_id.get(str(a.get("islandId", "")), {})
		var p: Array = a.get("position", [0, 0, 0])
		_check("anchor inside island " + aid, not island.is_empty() and _point_in_polygon(float(p[0]), float(p[2]), island.get("polygon", [])), str(p))
		_check("anchor linked facility " + aid, ids.has(str(a.get("linkedFacilityId", ""))), str(a.get("linkedFacilityId", "")))
	var capabilities: Array = shell.get("capabilities", [])
	_check("10 capabilities", capabilities.size() == 10, str(capabilities.size()))
	var cap_ids := {}
	for cap_value in capabilities:
		if typeof(cap_value) == TYPE_DICTIONARY:
			var c: Dictionary = cap_value
			var cid := str(c.get("capabilityId", ""))
			_check("unique capability " + cid, not cap_ids.has(cid), cid)
			cap_ids[cid] = true
			_check("capability status " + cid, ["implemented", "partial", "planned", "placeholder"].has(str(c.get("status", ""))), str(c.get("status", "")))
	var exploration_points: Array = shell.get("explorationPoints", [])
	_check("16 exploration points", exploration_points.size() == 16, str(exploration_points.size()))
	var explore_ids := {}
	for point_value in exploration_points:
		if typeof(point_value) != TYPE_DICTIONARY:
			continue
		var point: Dictionary = point_value
		var pid := str(point.get("pointId", ""))
		_check("unique exploration point " + pid, not explore_ids.has(pid), pid)
		explore_ids[pid] = true
		var island: Dictionary = island_by_id.get(str(point.get("islandId", "")), {})
		var p: Array = point.get("position", [0, 0, 0])
		_check("exploration point inside island " + pid, not island.is_empty() and _point_in_polygon(float(p[0]), float(p[2]), island.get("polygon", [])), str(p))
	_check("9 bridges", shell.get("bridges", []).size() == 9, str(shell.get("bridges", []).size()))
	_check("6 portals", shell.get("portals", []).size() == 6, str(shell.get("portals", []).size()))
	_check("≥24 paths", shell.get("paths", []).size() >= 24, str(shell.get("paths", []).size()))

func _check_navigation(shell: Dictionary) -> void:
	var nav: Dictionary = shell.get("navigation", {})
	var nodes: Array = nav.get("nodes", [])
	var edges: Array = nav.get("edges", [])
	var adjacency := {}
	for node_value in nodes:
		if typeof(node_value) == TYPE_DICTIONARY:
			adjacency[str(node_value.get("nodeId", ""))] = []
	for edge_value in edges:
		if typeof(edge_value) != TYPE_DICTIONARY:
			continue
		var e: Dictionary = edge_value
		var from_id := str(e.get("from", ""))
		var to_id := str(e.get("to", ""))
		if not adjacency.has(from_id) or not adjacency.has(to_id):
			_check("nav edge endpoints " + from_id + "->" + to_id, false)
			continue
		adjacency[from_id].append(to_id)
		if bool(e.get("bidirectional", true)):
			adjacency[to_id].append(from_id)
	var reached := {"nav.island.central": true}
	var queue: Array = ["nav.island.central"]
	while not queue.is_empty():
		var current: String = queue.pop_front()
		for next_id in adjacency.get(current, []):
			if not reached.has(next_id):
				reached[next_id] = true
				queue.append(next_id)
	var unreachable_islands: Array = []
	for node_value in nodes:
		if typeof(node_value) != TYPE_DICTIONARY:
			continue
		var n: Dictionary = node_value
		var nid := str(n.get("nodeId", ""))
		if str(n.get("kind", "")) == "island" and not reached.has(nid):
			unreachable_islands.append(nid)
	_check("all island hubs reachable", unreachable_islands.is_empty(), str(unreachable_islands))
	var unreachable_facilities: Array = []
	for node_value in nodes:
		if typeof(node_value) != TYPE_DICTIONARY:
			continue
		var n: Dictionary = node_value
		if str(n.get("kind", "")) == "facility" and not reached.has(str(n.get("nodeId", ""))):
			unreachable_facilities.append(str(n.get("nodeId", "")))
	_check("all facility nodes reachable", unreachable_facilities.is_empty(), str(unreachable_facilities))

func _check_scene(world: Node, shell: Dictionary) -> void:
	var facility_nodes := world.find_children("Facility_*", "", true, false)
	_check("36 facility nodes in scene", facility_nodes.size() == 36, str(facility_nodes.size()))
	var mesh_count := _count_type(world, "MeshInstance3D")
	_check("scene mesh count > 250", mesh_count > 250, str(mesh_count))
	var body_count := _count_type(world, "StaticBody3D")
	_check("scene static collision > 20", body_count > 20, str(body_count))
	var empty_visuals: Array = []
	var position_mismatch: Array = []
	for node in facility_nodes:
		# Check the real GLB surface, excluding floating markers and UI rings.
		# A complete building can use one batched mesh.
		var visual := node.get_node_or_null("FacilityVisual") as Node3D
		var triangles := 0
		if visual:
			for child in visual.find_children("*","MeshInstance3D",true,false):
				var mi := child as MeshInstance3D
				if mi.mesh == null or not mi.is_visible_in_tree(): continue
				triangles += mi.mesh.get_faces().size() / 3
		if triangles < 1000 or _count_type(node,"StaticBody3D") == 0:
			empty_visuals.append("%s:%d triangles" % [node.name, triangles])
		var data: Variant = node.get("facility")
		if data is Dictionary and not (data as Dictionary).is_empty():
			var f: Dictionary = data
			var expected: Vector3 = _wa.call("vec3", f.get("position", [0, 0, 0]))
			if node.global_position.distance_to(expected) > 0.05:
				position_mismatch.append("%s %s vs %s" % [node.name, str(node.global_position), str(expected)])
	_check("every facility has real visual", empty_visuals.is_empty(), str(empty_visuals))
	_check("facility node positions match data", position_mismatch.is_empty(), str(position_mismatch))
	var npc_nodes := world.find_children("NPC_*", "", true, false)
	var anchored_npcs := npc_nodes.filter(func(n): return str(n.name).begins_with("NPC_npc_anchor"))
	var ambient_npcs := npc_nodes.filter(func(n): return str(n.name).begins_with("NPC_npc_ambient"))
	_check("22 anchored NPC nodes", anchored_npcs.size() == 22, str(anchored_npcs.size()))
	_check("10 ambient NPC nodes", ambient_npcs.size() == 10, str(ambient_npcs.size()))
	var lore_nodes := world.find_children("Lore_*", "", true, false)
	_check("16 exploration point nodes", lore_nodes.size() == 16, str(lore_nodes.size()))
	var portal_nodes := world.find_children("Portal_*", "", true, false)
	_check("5 portal nodes (cave via facility 34)", portal_nodes.size() == 5, str(portal_nodes.size()))
	var hud := root.get_node_or_null("HUD")
	if hud == null:
		var huds := world.find_children("HUD", "", true, false)
		if not huds.is_empty():
			hud = huds[0]
	if hud != null:
		var panel := hud.get_node_or_null("HUDRoot/MinimapPanel")
		_check("default minimap hidden", panel != null and not (panel as Control).visible, str(panel != null))
	else:
		_check("HUD exists", false)
	var map_ui := world.get_node_or_null("ShellMapOverlay")
	_check("ShellMapOverlay exists", map_ui != null)
	if map_ui != null:
		_check("ShellMapOverlay open_map", map_ui.has_method("open_map"))
		if map_ui.has_method("open_map"):
			map_ui.call("open_map", "explore")
			await process_frame
			_check("world map opens", bool(map_ui.call("is_modal_open")))
			map_ui.call("close_map")
	var player := root.get_node_or_null("Player")
	if player == null:
		var players := world.find_children("Player", "", true, false)
		if not players.is_empty():
			player = players[0]
	_check("player exists", player != null)
	if player != null:
		_check("player spawn y on central surface", player.global_position.y > -1.0 and player.global_position.y < 2.0, str(player.global_position))
	var camera := root.get_node_or_null("IsometricCamera")
	if camera == null:
		var cameras := world.find_children("IsometricCamera", "", true, false)
		if not cameras.is_empty():
			camera = cameras[0]
	_check("shell camera exists", camera != null)
	if camera != null:
		_check("walking camera uses perspective", camera.projection == Camera3D.PROJECTION_PERSPECTIVE)
		if camera.has_method("set_overview"):
			camera.call("set_overview", true, Vector3.ZERO, 160.0)
			_check("orthographic atlas size 160", camera.projection == Camera3D.PROJECTION_ORTHOGONAL and absf(camera.size - 160.0) < 0.5, str(camera.size))
			camera.call("set_overview", false, Vector3.ZERO, 27.0)
			_check("perspective restored", camera.projection == Camera3D.PROJECTION_PERSPECTIVE)
	if player and camera:
		await _check_gardens(world, player, camera, shell)
	var prompt_ok := false
	for node in facility_nodes:
		var data: Variant = node.get("facility")
		if data is Dictionary and str((data as Dictionary).get("facilityId", "")) == "facility.11.chemistry-bench":
			var prompt := str(node.call("get_prompt"))
			prompt_ok = prompt != ""
			break
	_check("chemistry facility prompt", prompt_ok)

func _check_gardens(world: Node, player: CharacterBody3D, camera: Camera3D, shell: Dictionary) -> void:
	var start := player.global_position
	var space := player.get_world_3d().direct_space_state
	for id in ["island.central","island.science","island.workshop"]:
		var lawn := world.get_node_or_null("Island_"+id.replace(".", "_")+"/Garden/Meadow") as MeshInstance3D
		_check("sculpted walkable terrain "+id, lawn != null and lawn.mesh.get_aabb().size.y > 4.0)
		for f in shell.facilities:
			if f.islandId != id:
				continue
			var pos := Vector3(f.approach[0],f.position[1],f.approach[1])
			var ray := PhysicsRayQueryParameters3D.create(pos+Vector3.UP*2,pos-Vector3.UP,1,[player.get_rid()])
			var hit := space.intersect_ray(ray)
			_check("approach on ground "+str(f.facilityId), not hit.is_empty() and absf(hit.position.y-pos.y)<.5, str(hit.get("position")))
	# Real movement along camera-forward from all three arrivals, including the arch clearance.
	for route in [[KEY_F6,"world-gate",255],[KEY_F9,"lab",480],[KEY_F10,"workshop",270]]:
		var key := InputEventKey.new()
		key.keycode = route[0]
		key.pressed = true
		world.call("_unhandled_input",key)
		var target: Dictionary
		for f in shell.facilities:
			if f.visual.kind == route[1]:
				target = f
		var goal := Vector3(target.position[0],target.position[1],target.position[2])
		var best := 9999.0
		var was_near := false
		var press := InputEventKey.new()
		press.keycode = KEY_W
		press.pressed = true
		Input.parse_input_event(press)
		for frame in route[2]:
			await physics_frame
			best = minf(best,player.global_position.distance_to(goal))
			if world.interaction_manager.get_current_interaction_id() == target.interaction.interactableId:
				was_near = true
		var release := InputEventKey.new()
		release.keycode = KEY_W
		release.pressed = false
		Input.parse_input_event(release)
		_check("walk to "+route[1], was_near and best <= target.interaction.range, str(best)+" m, stop="+str(player.global_position))
		_check("camera sees student "+route[1], camera.is_position_in_frustum(player.global_position+Vector3.UP))
	var jump := InputEventKey.new()
	jump.keycode = KEY_F5
	jump.pressed = true
	world.call("_unhandled_input",jump)
	for frame in 12:
		await process_frame
	_check("F5 selects chemistry instructor",world.interaction_manager.get_current_interaction_id()=="npc.anchor.chemistry.mentor")
	var walk := InputEventKey.new()
	walk.keycode = KEY_W
	walk.pressed = true
	Input.parse_input_event(walk)
	var reached := false
	for frame in 165:
		await physics_frame
		if world.interaction_manager.get_current_interaction_id() == "int.facility.11.chemistry-bench":
			reached = true
			break
	var stop := InputEventKey.new()
	stop.keycode = KEY_W
	Input.parse_input_event(stop)
	_check("walk from mentor to chemistry bench", reached, str(player.global_position))
	player.call("teleport",start)
	camera.call("snap_to_target")

func _check_teaching() -> void:
	var director := root.get_node_or_null("TeachingDirector")
	if director == null:
		var directors := root.find_children("TeachingDirector", "", true, false)
		if not directors.is_empty():
			director = directors[0]
	_check("TeachingDirector exists", director != null)
	if director == null:
		return
	var lesson: Variant = director.call("lesson_for_npc", "npc.anchor.chemistry.mentor")
	_check("chemistry lesson resolves", lesson != null, str(lesson))
	if lesson != null:
		_check("chemistry lesson id", str(lesson.get("lesson_id")) == "lesson.shell.chemistry-bonds", str(lesson.get("lesson_id")))
		var station: Dictionary = lesson.get("station")
		_check("station binding id", str(station.get("interactableId", "")) == "int.facility.11.chemistry-bench", str(station))
	var runtime_script := load("res://scripts/quest/QuestRuntime.gd")
	var runtime: Object = runtime_script.new()
	_check("orientation quest active", runtime.is_active("quest.shell.orientation"), runtime.get_status("quest.shell.orientation"))

func _check_save() -> void:
	var save_client := root.get_node_or_null("/root/SaveClient")
	_check("SaveClient exists", save_client != null)
	if save_client == null:
		return
	save_client.request_save()
	for index in 30:
		await process_frame
	var path := "user://saves/save-" + WORLD_ID + ".json"
	var exists := FileAccess.file_exists(path)
	_check("local save file written", exists, path)
	if exists:
		var file := FileAccess.open(path, FileAccess.READ)
		var parsed: Variant = JSON.parse_string(file.get_as_text())
		file.close()
		_check("save JSON parses", parsed is Dictionary)
		if parsed is Dictionary:
			_check("save worldId", str((parsed as Dictionary).get("worldId", "")) == WORLD_ID, str((parsed as Dictionary).get("worldId", "")))

func _check(name: String, ok: bool, detail: String = "") -> void:
	_results.append({"name": name, "ok": ok, "detail": detail})
	if not ok:
		_fail += 1
	print(("[PASS] " if ok else "[FAIL] ") + name + ((" | " + detail) if detail != "" else ""))

func _finish() -> void:
	var passed := 0
	for item in _results:
		if bool(item.get("ok", false)):
			passed += 1
	var summary := {
		"schemaVersion": "world-shell-test/1.0",
		"worldId": WORLD_ID,
		"total": _results.size(),
		"passed": passed,
		"failed": _fail,
		"results": _results,
		"timestamp": Time.get_datetime_string_from_system(),
	}
	var path := _out_path
	if path.begins_with("res://"):
		path = ProjectSettings.globalize_path(path)
	var dir := path.get_base_dir()
	DirAccess.make_dir_recursive_absolute(dir)
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify(summary, "  "))
		file.close()
	print("[WorldShellTest] %d/%d passed, %d failed -> %s" % [passed, _results.size(), _fail, path])
	quit(0 if _fail == 0 else 1)

func _point_in_polygon(x: float, z: float, polygon: Array) -> bool:
	var inside := false
	var count := polygon.size()
	if count < 3:
		return false
	var j := count - 1
	for i in count:
		var pi: Array = polygon[i]
		var pj: Array = polygon[j]
		var xi := float(pi[0])
		var zi := float(pi[1])
		var xj := float(pj[0])
		var zj := float(pj[1])
		if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi:
			inside = not inside
		j = i
	return inside

func _count_type(node: Node, type_name: String) -> int:
	var count := 1 if node.is_class(type_name) else 0
	for child in node.get_children():
		count += _count_type(child, type_name)
	return count
