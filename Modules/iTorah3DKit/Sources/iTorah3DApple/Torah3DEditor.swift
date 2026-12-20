#if canImport(RealityKit) && (os(iOS) || os(macOS))
import RealityKit
import SwiftUI
import iTorah3DKit

/// Inline, read-only viewer. Supply a camera binding for shared navigation.
public struct Torah3DViewer: View {
    private let surface: SceneSurface

    public init(scene: Scene3D, camera: Binding<SceneCamera?>? = nil,
                onOpenSource: ((String) -> Void)? = nil) {
        surface = SceneSurface(scene: .constant(scene), editing: false, shared: camera, open: onOpenSource)
    }

    public var body: some View { surface.id(surface.scene.document.id) }
}

/// Edits a validated draft. The host owns operation submission, revision and persistence.
public struct Torah3DEditor: View {
    private let surface: SceneSurface

    public init(scene: Binding<Scene3D>, camera: Binding<SceneCamera?>? = nil,
                onOpenSource: ((String) -> Void)? = nil) {
        surface = SceneSurface(scene: scene, editing: true, shared: camera, open: onOpenSource)
    }

    public var body: some View { surface.id(surface.scene.document.id) }
}

private struct SceneSurface: View {
    @Binding var scene: Scene3D
    let editing: Bool
    let shared: Binding<SceneCamera?>?
    let open: ((String) -> Void)?
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.scenePhase) private var phase
    @State private var engine: SceneRenderer?
    @State private var camera = SceneCamera(sceneID: "", position: [1,1,1], target: [0,0,0])
    @State private var dragStart: SceneCamera?
    @State private var pinchStart: SceneCamera?
    @State private var pan = false
    @State private var playing = false
    @State private var failed = false
    @State private var aspect: Float = 1

    private var steps: [Double] { Set(scene.timeline.map(\.time) + [0]).sorted() }
    private var end: Double { steps.last ?? 0 }
    private var selected: SceneNode? { scene.nodes.first { $0.id == camera.selection } }

    var body: some View {
        VStack(spacing: 6) {
            canvas
            if failed { Text("שגיאה בעדכון ההמחשה").foregroundStyle(.red) }
            controls
            if end > 0 { timeline }
            if editing { inspector }
        }
        .onAppear {
            let renderer = SceneRenderer()
            engine = renderer
            camera.sceneID = scene.document.id
            update(renderer)
            if let state = shared?.wrappedValue, accepts(state) { camera = state }
            else { renderer.fit(&camera, .isometric, aspect: aspect) }
            renderer.point(camera)
        }
        .onDisappear { playing = false; engine = nil }
        .onChange(of: phase) { if phase != .active { playing = false } }
        .onChange(of: reduceMotion) { if reduceMotion { playing = false } }
        .onChange(of: scene) {
            if selected == nil { camera.selection = nil }
            if !scene.variants.contains(where: { $0.id == camera.variant }) { camera.variant = nil }
            camera.time = min(end, camera.time)
            if let engine { update(engine) }
        }
        .onChange(of: shared?.wrappedValue) {
            if let state = shared?.wrappedValue, state != camera, accepts(state) {
                playing = false
                camera = state
            }
        }
        .onChange(of: camera) { old, new in
            guard let engine else { return }
            if old.time != new.time || old.selection != new.selection || old.variant != new.variant {
                update(engine)
            }
            engine.point(new)
            if let shared, shared.wrappedValue != new { shared.wrappedValue = new }
        }
        .task(id: playing) {
            guard playing else { return }
            let clock = ContinuousClock()
            let start = clock.now
            let initial = camera.time
            while playing && !Task.isCancelled {
                do { try await Task.sleep(for: .milliseconds(33)) } catch { return }
                let elapsed = start.duration(to: clock.now).components
                camera.time = min(end, initial + Double(elapsed.seconds) + Double(elapsed.attoseconds) / 1e18)
                if camera.time >= end { playing = false }
            }
        }
    }

    private func accepts(_ state: SceneCamera) -> Bool {
        state.valid(for: scene.document.id) && state.time <= end &&
        (state.selection == nil || scene.nodes.contains { $0.id == state.selection }) &&
        (state.variant == nil || scene.variants.contains { $0.id == state.variant })
    }

    private func update(_ renderer: SceneRenderer) {
        do {
            let nodes = try scene.evaluated(at: camera.time, variantID: camera.variant)
            try renderer.render(nodes, id: scene.document.id, selection: camera.selection)
            failed = false
        } catch { failed = true; playing = false }
    }

    private var canvas: some View {
        GeometryReader { proxy in
            ZStack {
                if let engine {
                    RealityView { content in
                        content.camera = .virtual
                        content.add(engine.root)
                    }
                    .gesture(SpatialTapGesture().targetedToAnyEntity().onEnded { tap in
                        camera.selection = tap.entity.name
                    })
                    .simultaneousGesture(DragGesture().onChanged { value in
                        if dragStart == nil { dragStart = camera }
                        guard var next = dragStart else { return }
                        let base = Float(max(1, proxy.size.height))
                        next.move(dx: Float(value.translation.width) / base,
                                  dy: Float(value.translation.height) / base, pan: pan)
                        camera.position = next.position
                        camera.target = next.target
                    }.onEnded { _ in dragStart = nil })
                    .simultaneousGesture(MagnifyGesture().onChanged { value in
                        if pinchStart == nil { pinchStart = camera }
                        guard var next = pinchStart else { return }
                        next.move(zoom: Float(value.magnification))
                        camera.position = next.position
                    }.onEnded { _ in pinchStart = nil })
                    .accessibilityLabel("המחשה תלת־ממדית")
                    .accessibilityAdjustableAction { direction in
                        camera.move(zoom: direction == .increment ? 1.2 : 1 / 1.2)
                    }
                    .focusable()
                    .onKeyPress(keys: [.leftArrow, .rightArrow, .upArrow, .downArrow]) { key in
                        let dx: Float = key.key == .leftArrow ? -0.05 : key.key == .rightArrow ? 0.05 : 0
                        let dy: Float = key.key == .upArrow ? -0.05 : key.key == .downArrow ? 0.05 : 0
                        camera.move(dx: dx, dy: dy, pan: pan)
                        return .handled
                    }
                }
            }
            .onChange(of: proxy.size, initial: true) { _, size in
                aspect = Float(size.width / max(1, size.height))
                if shared?.wrappedValue == nil { engine?.fit(&camera, .isometric, aspect: aspect) }
            }
        }
        .frame(minHeight: 180)
        .background(.quaternary.opacity(0.3), in: RoundedRectangle(cornerRadius: 14))
        .clipShape(RoundedRectangle(cornerRadius: 14))
    }

    private var controls: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack {
                if editing {
                    Menu {
                        Button("מחיצה") { insert("wall",[2,1,0.1]) }
                        Button("פתח") { insert("opening",[1,2,0.1]) }
                        Button("תיבה") { insert("box",[1,1,1]) }
                        Button("גליל") { insert("cylinder",[1,1,1]) }
                        Button("כיתוב") { insert("label",[1,0.3,0.01]) }
                        Button("חץ") { insert("arrow",[1,1,1]) }
                        Button("מידה") { insert("measurement",[1,1,1]) }
                    } label: { Label("הוספה",systemImage: "plus") }
                }
                Menu {
                    ForEach(SceneCamera.Preset.allCases, id: \.self) { preset in
                        Button(preset.rawValue) { engine?.fit(&camera, preset, aspect: aspect) }
                    }
                } label: { Label("מבט", systemImage: "cube") }
                Button("התאמה", systemImage: "viewfinder") {
                    engine?.measure()
                    engine?.fit(&camera, .isometric, aspect: aspect)
                }
                Toggle("הזזה", systemImage: "hand.draw", isOn: $pan).toggleStyle(.button)
                Button("הגדלה", systemImage: "plus.magnifyingglass") { camera.move(zoom: 1.25) }
                Button("הקטנה", systemImage: "minus.magnifyingglass") { camera.move(zoom: 0.8) }
                Picker("רכיב", selection: $camera.selection) {
                    Text("הכול").tag(String?.none)
                    ForEach(scene.nodes, id: \.id) { node in Text(node.label ?? node.id).tag(Optional(node.id)) }
                }.labelsHidden().pickerStyle(.menu)
                if let selected, let open {
                    Button("מקור", systemImage: "book") { open(selected.id) }
                }
                if !scene.variants.isEmpty {
                    Picker("גרסה", selection: $camera.variant) {
                        Text("מקור").tag(String?.none)
                        ForEach(scene.variants, id: \.id) { variant in Text(variant.title).tag(Optional(variant.id)) }
                    }.labelsHidden().pickerStyle(.menu)
                }
            }
            .buttonStyle(.bordered)
            .labelStyle(.iconOnly)
        }
    }

    private var timeline: some View {
        HStack {
            Button("איפוס", systemImage: "backward.end") { playing = false; camera.time = 0 }
            Button("קודם", systemImage: "backward.frame") {
                playing = false
                camera.time = steps.last { $0 < camera.time } ?? 0
            }
            if !reduceMotion {
                Button(playing ? "השהיה" : "ניגון", systemImage: playing ? "pause.fill" : "play.fill") {
                    if camera.time >= end { camera.time = 0 }
                    playing.toggle()
                }
            }
            Button("הבא", systemImage: "forward.frame") {
                playing = false
                camera.time = steps.first { $0 > camera.time } ?? end
            }
            Slider(value: $camera.time, in: 0...end, onEditingChanged: { _ in playing = false }) {
                Text("זמן")
            }
            Text(camera.time, format: .number.precision(.fractionLength(1))).monospacedDigit()
        }
        .labelStyle(.iconOnly)
    }

    private func insert(_ kind: String, _ size: [Double]) {
        let id = UUID().uuidString.lowercased()
        let node = SceneNode(id: id, kind: kind, position: [0,size[1]/2,0], size: size,
                             color: "#32748C", label: kind == "label" ? "כיתוב" : nil,
                             points: ["arrow","measurement"].contains(kind) ? [[-0.5,0,0],[0.5,0,0]] : [])
        do {
            scene = try scene.adding(node)
            camera.selection = id
        } catch { failed = true }
    }

    private var inspector: some View {
        ScrollView(.vertical) {
            ForEach(scene.parameters, id: \.id) { parameter in
                HStack {
                    Text(parameter.id)
                    Slider(value: Binding(get: { parameter.value }, set: { value in
                        do { scene = try scene.setting(parameterID: parameter.id, value: value) }
                        catch { failed = true }
                    }), in: parameter.min...parameter.max) { Text(parameter.id) }
                    Text(parameter.value, format: .number.precision(.fractionLength(0...3)))
                    Text(parameter.unit)
                }
            }
            if let selected {
                HStack {
                    TextField("כיתוב",text: Binding(get: { self.selected?.label ?? "" },set: { label in
                        guard var node = self.selected else { return }
                        node.label = label
                        do { scene = try scene.replacing(node) } catch { failed = true }
                    }))
                    Button("מחיקה",systemImage: "trash",role: .destructive) {
                        do { scene = try scene.removing(nodeID: selected.id); camera.selection = nil }
                        catch { failed = true }
                    }
                }
                ForEach(0..<3, id: \.self) { index in
                    HStack {
                        coordinate(selected.id, index, dimension: false)
                        coordinate(selected.id, index, dimension: true)
                    }
                }
            }
        }
        .frame(maxHeight: scene.parameters.isEmpty && selected == nil ? 0 : 152)
    }

    private func coordinate(_ id: String, _ index: Int, dimension: Bool) -> some View {
        let name = (dimension ? ["רוחב", "גובה", "עומק"] : ["X", "Y", "Z"])[index]
        let value = Binding<Double>(get: {
            guard let node = scene.nodes.first(where: { $0.id == id }) else { return 0 }
            return dimension ? node.size[index] : node.position[index]
        }, set: { number in
            guard var node = scene.nodes.first(where: { $0.id == id }) else { return }
            if dimension { node.size[index] = number } else { node.position[index] = number }
            do { scene = try scene.replacing(node); failed = false }
            catch { failed = true }
        })
        return HStack {
            Text(name)
            TextField(name, value: value, format: .number).textFieldStyle(.roundedBorder)
        }
    }
}
#endif
