import time


class logger:
    def __init__(self, name):
        self.name = name
        self.message = ""
        self.start_time = time.time()
        self.error_type = ["INFO", "WARNING", "ERROR", "CRITICAL"]

    def log(self, message, error_type="INFO"):
        if error_type not in self.error_type:
            error_type = "INFO"
        print(f"[{self.name}] {error_type}: {message} (Time: {time.time() - self.start_time:.2f}s)")
