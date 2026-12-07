# UFStream - Streaming Platform Database

PostgreSQL database for a fictional streaming service (Databases course, UFSCar), with business rules enforced in the database and a churn prediction model on top.

## Contents
- `init.sql` - schema (11 tables), PL/pgSQL and PL/Python setup
- `triggers_parte2.sql` - triggers that mark content as watched and limit the number of profiles per plan
- `views.sql` - catalog and engagement dashboard views
- `gerar_seed.py` / `seed_data.sql` - synthetic data generator and generated data
- `churn_prediction.py` - Random Forest churn model using features aggregated by SQL
- `docker-compose.yml`, `dockerfile` - PostgreSQL with PL/Python

## Run
```bash
docker compose up -d --build
pip install psycopg2-binary pandas numpy scikit-learn
python churn_prediction.py
```
The credentials in `docker-compose.yml` are local development defaults only.

**Stack:** PostgreSQL, SQL, PL/pgSQL, PL/Python, Docker, Python, scikit-learn.
