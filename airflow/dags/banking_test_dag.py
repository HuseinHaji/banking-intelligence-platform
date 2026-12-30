import pendulum

from airflow.sdk import dag, task


@dag(
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    tags=["banking", "learning"]
)
def banking_test_pipeline():

    @task
    def extract():
        print("Extracting banking data")

    @task
    def validate():
        print("Validating banking data")

    @task
    def load():
        print("Loading banking data")

    extract() >> validate() >> load()


banking_test_pipeline()