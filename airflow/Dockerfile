FROM apache/airflow:3.4.0-python3.12

# Spark needs a JVM
USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless \
    && apt-get clean && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/default-java

USER airflow
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" pyspark==4.3.0
