import os

from config import MESSAGE_ID_FILE, MESSAGE_ID_SAVE_EVERY


class MessageCounter:
    """Message ID counter that survives reboots and power loss.

    Writing flash on every message would wear it out, so IDs are reserved
    in blocks: the file stores the end of the current block and is only
    rewritten once every MESSAGE_ID_SAVE_EVERY messages. After a power loss
    the counter resumes at the end of the last saved block, so IDs always
    increase and never repeat, but may skip up to MESSAGE_ID_SAVE_EVERY.
    """

    def __init__(self):
        self.value = self._load()
        self.reserved_until = self.value
        print("Message ID resumes after:", self.value)

    def _load(self):

        try:
            with open(MESSAGE_ID_FILE) as file:
                return int(file.read().strip())

        except (OSError, ValueError):
            return 0

    def _save(self, value):

        temp_file = MESSAGE_ID_FILE + ".tmp"

        try:
            # Write to a temp file, then rename, so a power cut mid-write
            # never leaves a corrupt counter file behind.
            with open(temp_file, "w") as file:
                file.write(str(value))

            try:
                os.rename(temp_file, MESSAGE_ID_FILE)

            except OSError:
                # FAT can't rename over an existing file
                os.remove(MESSAGE_ID_FILE)
                os.rename(temp_file, MESSAGE_ID_FILE)

            return True

        except OSError as error:
            print("Message ID save error:", error)
            return False

    def next(self):

        self.value += 1

        if self.value > self.reserved_until:
            new_limit = self.value + MESSAGE_ID_SAVE_EVERY - 1

            if self._save(new_limit):
                self.reserved_until = new_limit

        return self.value
