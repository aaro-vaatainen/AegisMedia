# Deletion And Export

User export creates a ZIP containing media records, output refs, decrypted exportable analysis rows, and audit events.

Deletion pending marks user media and user keys as `deletion_pending`. Finalization removes local blobs where present and destroys the encrypted user key record.

If encrypted blobs remain after key destruction, describe the result as crypto-shredded, not physically deleted.
