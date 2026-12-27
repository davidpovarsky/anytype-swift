struct SimpleSearchListItem: Identifiable, Hashable {
    let icon: Icon?
    let title: String
    // The engine's own name when `title` is its translation: both can be searched
    var storedTitle: String? = nil
    @EquatableNoop var onTap: () -> Void
    
    var id: Int { hashValue }
}
