from airflow import DAG
from airflow.operators.python_operator import PythonOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'quang_duy',
    'depends_on_past': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

# Tách biệt luồng Offline Retraining ra khỏi luồng Online Inference
with DAG('skill_registry_retrain_pipeline', 
         default_args=default_args, 
         schedule_interval='@weekly', # Lịch chạy định kỳ mỗi tuần
         start_date=datetime(2026, 10, 22),
         catchup=False) as dag:

    # Task 1: Theo dõi Tỷ lệ kỹ năng lạ OOV (Mục tiêu <= 3%)
    monitor_oov_task = PythonOperator(
        task_id='monitor_out_of_vocabulary_rate',
        python_callable=check_oov_logs
    )

    # Task 2: Chuẩn bị dữ liệu và cào thêm Hard Negatives (VD: Java vs JavaScript)
    prep_training_data_task = PythonOperator(
        task_id='prepare_hard_negatives_and_triplets',
        python_callable=generate_new_triplets
    )

    # Task 3: Fine-tune mô hình XLM-RoBERTa (Chỉ kích hoạt nếu OOV > 3%)
    retrain_model_task = PythonOperator(
        task_id='retrain_embedding_model',
        python_callable=fine_tune_model
    )

    # Task 4: Kiểm tra độ hội tụ (Delta Loss <= 0.05) trước khi đẩy vào Registry
    evaluate_model_task = PythonOperator(
        task_id='evaluate_delta_loss',
        python_callable=evaluate_model_metrics
    )

    monitor_oov_task >> prep_training_data_task >> retrain_model_task >> evaluate_model_task