import os

if os.environ.get('USE_MYSQL') == '1':
    import pymysql

    pymysql.install_as_MySQLdb()
