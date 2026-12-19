extends SceneTree
func probe(p):
	var ps = load(p)
	if ps == null: return
	var root = ps.instantiate()
	var box := AABB()
	var first := true
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null: continue
		var b: AABB = mi.mesh.get_aabb()
		if first: box = b; first = false
		else: box = box.merge(b)
	print(p.get_file(), " size=", box.size, " pos=", box.position)
	root.free()
func _init():
	for f in ["kn-tree-oak.glb","kn-tree-pine-tall.glb","kn-tree-small.glb","kn-shop-a.glb","kn-shop-f.glb","kn-cart.glb","kn-lantern.glb"]:
		probe("res://assets/models/" + f)
	quit()