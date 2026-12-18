"""Project package.

PyMySQL lets Django talk to MariaDB/MySQL on hosts without libmysqlclient.
Django expects the mysqlclient version tuple, so it is set before registering
PyMySQL as MySQLdb.
"""

try:
    import pymysql

    pymysql.version_info = (2, 2, 1, "final", 0)
    pymysql.install_as_MySQLdb()
except ImportError:  # SQLite-only installs do not need the MySQL driver.
    pass
