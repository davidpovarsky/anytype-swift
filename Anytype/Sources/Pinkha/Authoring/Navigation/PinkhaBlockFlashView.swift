import Assets
import UIKit

/// The chat's MessageFlash for an editor row: same color, delay and duration, so a jump to a
/// block that was already on screen is still visible.
/// It sits behind the rows as its own view because the editor resets each cell's background
/// whenever the cell is configured or reused.
final class PinkhaBlockFlashView: UIView {
    @discardableResult
    static func show(frame: CGRect, in collectionView: UICollectionView) -> PinkhaBlockFlashView {
        // A repeated tap restarts the flash instead of stacking darker layers.
        collectionView.subviews.filter { $0 is PinkhaBlockFlashView }.forEach { $0.removeFromSuperview() }
        let flash = PinkhaBlockFlashView(frame: frame)
        flash.backgroundColor = .Background.Chat.bubbleFlash
        flash.isUserInteractionEnabled = false
        flash.isAccessibilityElement = false
        flash.alpha = 0
        collectionView.insertSubview(flash, at: 0)
        UIView.animate(withDuration: 0.35, delay: 0.2, options: .curveEaseInOut) {
            flash.alpha = 1
        } completion: { _ in
            UIView.animate(withDuration: 0.35, delay: 0.05, options: .curveEaseInOut) {
                flash.alpha = 0
            } completion: { _ in flash.removeFromSuperview() }
        }
        return flash
    }
}
