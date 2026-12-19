class_name ComparisonBoard
extends VBoxContainer

signal changed

const TRENDS := ["increases", "decreases", "same"]
const RUN_SECONDS := 1.6
var _params: Dictionary
var _values: Array
var _runs: Dictionary = {}
var _prediction: OptionButton
var _condition: OptionButton
var _conclusion: OptionButton
var _run: Button
var _diagram: Control
var _readings: Label
var _elapsed := 0.0
var _running := false
var _visual_scale := 0.0

func setup(params: Dictionary) -> void:
    _params = params
    _values = params.get("values", [])
    add_theme_constant_override("separation", 9)
    var controlled := Label.new()
    controlled.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    controlled.text = "固定条件 · " + str(params.get("controls", ""))
    add_child(controlled)
    _prediction = _trend_picker("先预测：" + str(params.get("variable", "")) + "增大后会怎样？")

    var row := HBoxContainer.new()
    row.add_theme_constant_override("separation", 8)
    add_child(row)
    _condition = OptionButton.new()
    _condition.custom_minimum_size = Vector2(165, 42)
    for value in _values:
        _condition.add_item("%s %s %s" % [params.get("variable", ""), str(value), params.get("inputUnit", "")])
        var measured := ComparisonExperiment.measurement(str(params.model), float(value))
        if is_finite(measured):
            _visual_scale = maxf(_visual_scale, measured)
    _condition.item_selected.connect(func(_index: int): _refresh())
    row.add_child(_condition)
    _run = Button.new()
    _run.text = "运行这一组"
    _run.size_flags_horizontal = SIZE_EXPAND_FILL
    _run.pressed.connect(_start_run)
    row.add_child(_run)

    _diagram = Control.new()
    _diagram.custom_minimum_size.y = 107
    _diagram.draw.connect(_draw_measurement)
    add_child(_diagram)
    _readings = Label.new()
    _readings.add_theme_color_override("font_color", Palette.teal_dark())
    add_child(_readings)
    _conclusion = _trend_picker("根据记录：" + str(params.get("variable", "")) + "增大后会怎样？")
    set_process(false)
    _refresh()

func _trend_picker(prompt: String) -> OptionButton:
    var picker := OptionButton.new()
    picker.custom_minimum_size.y = 42
    picker.add_item(prompt)
    for label in ["变大", "变小", "不变"]:
        picker.add_item(label)
    picker.item_selected.connect(func(_index: int): _refresh())
    add_child(picker)
    return picker

func _start_run() -> void:
    _elapsed = 0.0
    _running = true
    set_process(true)
    _refresh()

func _process(delta: float) -> void:
    _elapsed += delta
    if _elapsed >= RUN_SECONDS:
        var input := float(_values[_condition.selected])
        _runs[input] = snappedf(ComparisonExperiment.measurement(str(_params.model), input), 0.001)
        _running = false
        set_process(false)
        _refresh()
    else:
        _diagram.queue_redraw()

func _draw_measurement() -> void:
    var size_px := _diagram.size
    var rail := Rect2(22, 64, maxf(1.0, size_px.x - 44.0), 10)
    _diagram.draw_rect(Rect2(Vector2.ZERO, size_px), Color("#e1ede6"))
    _diagram.draw_rect(rail, Color("#afc0af"))
    var input := float(_values[_condition.selected])
    var measurement := ComparisonExperiment.measurement(str(_params.model), input) if _running else float(_runs.get(input, 0))
    if not is_finite(measurement) or _visual_scale <= 0:
        return
    var progress := clampf(_elapsed / RUN_SECONDS, 0.0, 1.0) if _running else 1.0
    if str(_params.model) == "sliding-friction":
        progress = 1.0 - pow(1.0 - progress, 2.0)
    var distance := (rail.size.x - 22.0) * measurement / _visual_scale * progress
    if distance > 0.0:
        _diagram.draw_rect(Rect2(rail.position, Vector2(distance, rail.size.y)), Color("#3a8074"))
    if str(_params.model) == "sliding-friction":
        var cart := Rect2(rail.position.x + distance - 7, 34, 27, 20)
        _diagram.draw_rect(cart, Color("#995528"))
        _diagram.draw_circle(cart.position + Vector2(6, 22), 4, Color("#26352f"))
        _diagram.draw_circle(cart.position + Vector2(21, 22), 4, Color("#26352f"))

func _refresh() -> void:
    if _conclusion == null:
        return
    _prediction.disabled = _running or not _runs.is_empty()
    _condition.disabled = _running
    _run.disabled = _running or _prediction.selected == 0
    _run.text = "测量中…" if _running else "运行这一组"
    _conclusion.disabled = _running or _runs.size() != _values.size()
    var lines: PackedStringArray = ["%s → %s" % [_params.variable, _params.observable]]
    for raw in _values:
        var input := float(raw)
        var output := "等待测量"
        if _runs.has(input):
            output = "%.2f %s" % [_runs[input], _params.get("resultUnit", "")]
        lines.append("%s %s    %s" % [str(input), _params.get("inputUnit", ""), output])
    _readings.text = "\n".join(lines)
    _diagram.queue_redraw()
    changed.emit()

func progress_text() -> String:
    return "已测量 %d/%d 组" % [_runs.size(), _values.size()]

func is_complete() -> bool:
    return not _running and _runs.size() == _values.size() and _conclusion.selected > 0

func get_payload() -> Dictionary:
    var observations: Array = []
    for input in _values:
        observations.append({"input": float(input), "result": _runs[float(input)]})
    return {
        "prediction": TRENDS[_prediction.selected - 1], "observations": observations,
        "conclusion": TRENDS[_conclusion.selected - 1],
    }

func reset_board() -> void:
    _running = false
    set_process(false)
    _runs.clear()
    _prediction.select(0)
    _condition.select(0)
    _conclusion.select(0)
    _refresh()
