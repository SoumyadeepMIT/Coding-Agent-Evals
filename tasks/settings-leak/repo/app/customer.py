from app.settings import load


class Customer:
    def __init__(self, name, saved=None):
        self.name = name
        self.settings = load(saved or {})

    def change(self, key, value):
        self.settings[key] = value

    def set_alert(self, kind, on):
        self.settings["alerts"][kind] = on
