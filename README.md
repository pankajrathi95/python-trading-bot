# python-trading-bot

python3 manage.py makemigrations
python3 manage.py migrate
python3 manage.py createsuperuser
python3 manage.py migrate --run-syncdb
python3 manage.py runserver


## Resetting the ID column for any table

TRUNCATE <table_name> RESTART IDENTITY;

ALTER SEQUENCE <table_name>_id_seq RESTART WITH 1000;


