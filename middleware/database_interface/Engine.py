import pymysql as db


class Engine:
    def __init__(self, config):
        self.config = config
        self.remote = False
        if not config["user"] or not config["password"]:
            raise RuntimeError("Set OSPP_DB_USER and OSPP_DB_PASSWORD in .env")

    def connectRemote(self):
        from sshtunnel import SSHTunnelForwarder
        cfg = self.config
        if not cfg["ssh_user"] or not cfg["ssh_password"]:
            raise RuntimeError("Set OSPP_SSH_USER and OSPP_SSH_PASSWORD in .env")
        self.server = SSHTunnelForwarder(
            (cfg["ssh_host"], cfg["ssh_port"]),
            ssh_username=cfg["ssh_user"], ssh_password=cfg["ssh_password"],
            remote_bind_address=(cfg["host"], cfg["port"]),
            local_bind_address=("127.0.0.1", 0),
        )
        self.server.start()
        self.remote = True
        try:
            return self._connect("127.0.0.1", self.server.local_bind_port)
        except Exception:
            self.server.stop()
            raise

    def connectLocal(self):
        return self._connect(self.config["host"], self.config["port"])

    def _connect(self, host, port):
        cfg = self.config
        return db.connect(user=cfg["user"], password=cfg["password"],
                          database=cfg["database"], host=host, port=port)
