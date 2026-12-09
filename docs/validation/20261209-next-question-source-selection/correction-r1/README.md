# Close-action lifetime correction

The independent source peer identified that the new copy operation survived the Close button until onDisappear. Because the actual authorized reread can suspend, dismissal alone did not synchronously retire the operation. This is a source finding, not an observed App or device failure.

The sole correction calls retireSourceCitations() before the existing dismiss() in the existing Close action. It immediately clears the operation UUID, cancels the task and discards the original citation presentation. A late suspended read therefore cannot satisfy the existing operation/request guards. All other View code, Core, original and new fixtures, original clipboard and owner APIs remain byte-exact.

The published R1 source and proof are retained. The one-operation complete forward/reverse inverse and R2 entry identify the new View body. Core37, Swift/App, mounted RTL and clipboard/device remain NOT_RUN; independent source recheck remains pending.
