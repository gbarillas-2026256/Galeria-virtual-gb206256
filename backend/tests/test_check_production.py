from types import SimpleNamespace

from scripts.check_production import client_uses_ssl


def _conn(**inner):
    return SimpleNamespace(connection=SimpleNamespace(**inner))


def test_client_uses_ssl_reads_driver_info():
    assert client_uses_ssl(_conn(driver_connection=SimpleNamespace(pgconn=SimpleNamespace(ssl_in_use=True)))) is True
    assert client_uses_ssl(_conn(driver_connection=SimpleNamespace(pgconn=SimpleNamespace(ssl_in_use=False)))) is False
    assert client_uses_ssl(_conn(dbapi_connection=SimpleNamespace(pgconn=SimpleNamespace(ssl_in_use=True)))) is True
    assert client_uses_ssl(_conn(driver_connection=SimpleNamespace(info=SimpleNamespace(ssl_in_use=True)))) is True
    assert client_uses_ssl(_conn(driver_connection=SimpleNamespace(pgconn=None, info=SimpleNamespace(ssl_in_use=None)))) is None
    assert client_uses_ssl(SimpleNamespace(connection=None)) is None
