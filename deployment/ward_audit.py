"""Check direct grants and operational coverage without logging identities."""

from deployment.client import client, load
from deployment.dashboard import sql


def inspect(w, c):
    ns = "workspace." + c["schema"]
    for kind, name in [
        ("SCHEMA", ns),
        ("TABLE", ns + ".bronze_ward"),
        ("TABLE", ns + ".silver_ward"),
        ("VIEW", ns + ".gold_ward"),
        ("VOLUME", ns + ".landing"),
    ]:
        grants = sql(w, c, f"SHOW GRANTS ON {kind} {name}") or []
        if any(
            row[0].casefold() in {"users", "account users", "all users", "public"} for row in grants
        ):
            raise PermissionError("Broad project grant requires review")
        print(
            kind,
            name.split(".")[-1] if kind != "SCHEMA" else "project",
            len(grants),
            "visible grants",
        )
    for p in w.apps.get_permissions("careops360-network").access_control_list:
        if (p.group_name or "").casefold() in {"users", "account users", "all users", "public"}:
            raise PermissionError("Broad app access requires review")
    print("No broad grants visible. Review inherited access separately.")


if __name__ == "__main__":
    inspect(client(), load("workspace.bin"))
