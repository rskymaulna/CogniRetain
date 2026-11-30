---
tags:
- sentence-transformers
- sentence-similarity
- feature-extraction
- generated_from_trainer
- dataset_size:800
- loss:CosineSimilarityLoss
base_model: indobenchmark/indobert-base-p2
widget:
- source_sentence: Sebutkan dan jelaskan tiga manfaat penting dari penggunaan basis
    data bagi sebuah organisasi.
  sentences:
  - Integer atau Int digunakan untuk menyimpan bilangan bulat tanpa desimal, berukuran
    4 byte. Selain itu, decimal atau Dec digunakan untuk menyimpan bilangan desimal
    dengan presisi tertentu, cocok untuk aplikasi keuangan. Selanjutnya, tinyint digunakan
    untuk menyimpan bilangan bulat kecil berukuran 1 byte, ideal untuk data biner
    0 atau 1. Kemudian, smallint dan Mediumint digunakan untuk bilangan bulat dengan
    rentang menengah antara Tinyint dan Integer.
  - Yang saya ingat, basis data menghindari duplikasi data karena setiap data hanya
    tersimpan sekali. Selain itu, basis data memudahkan akses dan pembaruan data dari
    mana saja dan kapan saja. Selanjutnya, basis data menjaga keamanan dan privasi
    data dari akses yang tidak sah.
  - Untuk menjawab pertanyaan ini, pencadangan penuh (full backup) menyalin seluruh
    data dari basis data, memerlukan waktu dan ruang penyimpanan besar tetapi menyediakan
    salinan lengkap. Selain itu, pencadangan inkremental hanya menyalin data yang
    berubah sejak pencadangan terakhir, lebih efisien tetapi proses pemulihannya lebih
    kompleks. Selanjutnya, pencadangan diferensial menyalin data yang berubah sejak
    pencadangan penuh terakhir, mengurangi jumlah data yang perlu dipulihkan dibanding
    inkremental. Kemudian, full backup cocok digunakan secara periodik sebagai dasar
    pencadangan. Di samping itu, incremental backup cocok untuk menghemat ruang penyimpanan
    pada basis data yang sering berubah. Lebih lanjut, differential backup memberikan
    kompromi antara kecepatan backup dan kompleksitas pemulihan data.
- source_sentence: Apa yang dimaksud dengan basis data dan apa perbedaannya dengan
    data biasa?
  sentences:
  - Berdasarkan konsep yang telah dipelajari, atomicity (atomisitas) memastikan setiap
    transaksi dilakukan secara keseluruhan atau tidak sama sekali. Selain itu, consistency
    (konsistensi) memastikan setiap transaksi membawa basis data dari satu keadaan
    valid ke keadaan valid lainnya. Selanjutnya, durability (daya tahan) memastikan
    data yang telah di-commit akan tetap ada meskipun terjadi kegagalan sistem. Kemudian,
    aCID adalah akronim dari Atomicity, Consistency, Isolation, dan Durability. Di
    samping itu, sifat ACID penting untuk menjamin transaksi yang andal dan aman dalam
    sistem basis data.
  - Untuk menjawab pertanyaan ini, bEGIN atau START TRANSACTION digunakan untuk memulai
    sebuah transaksi baru. Selain itu, cOMMIT digunakan untuk menyimpan semua perubahan
    yang telah dilakukan selama transaksi ke dalam basis data secara permanen. Selanjutnya,
    rOLLBACK digunakan untuk membatalkan semua perubahan yang telah dilakukan selama
    transaksi, mengembalikan basis data ke kondisi sebelum transaksi dimulai. Kemudian,
    setelah COMMIT dijalankan, perubahan menjadi permanen dan terlihat oleh transaksi
    lain. Di samping itu, perintah BEGIN, COMMIT, dan ROLLBACK hanya berlaku untuk
    transaksi yang sedang berlangsung.
  - Sejauh yang saya pahami, data adalah fakta-fakta yang menggambarkan suatu kejadian
    nyata pada waktu tertentu, misalnya dari transaksi penjualan atau pembelian. Selain
    itu, basis data adalah kumpulan item data yang saling berhubungan, diorganisasikan
    berdasarkan skema atau struktur tertentu, dan tersimpan di hardware komputer.
    Selanjutnya, basis data dirancang agar data dapat dimanipulasi (diperbarui, dicari,
    dihapus, diolah) menggunakan software tertentu. Kemudian, informasi adalah hasil
    pengolahan data, misalnya berupa laporan keuangan atau laporan penjualan, sehingga
    data dan informasi berada pada tahap yang berbeda.
- source_sentence: Apa itu Event Scheduler dalam MySQL dan bagaimana cara mengaktifkannya?
  sentences:
  - Kalau tidak salah, mAX digunakan untuk mencari nilai maksimal dari suatu kolom.
  - Pada dasarnya, view adalah objek basis data yang merepresentasikan subset data
    dari satu atau lebih tabel, sering disebut tabel virtual. Selain itu, view digunakan
    untuk mempermudah penulisan query, menyembunyikan kolom yang bersifat rahasia,
    dan mempercepat penampilan data. Selanjutnya, view meningkatkan keamanan karena
    pengguna dapat diberikan akses terbatas hanya pada data yang relevan melalui view.
    Kemudian, view dibuat menggunakan sintaks CREATE VIEW nama_view AS SELECT kolom
    FROM nama_tabel WHERE kondisi. Di samping itu, view tidak menyimpan data aktual,
    tetapi menyediakan visibilitas yang konsisten terhadap data dari tabel aslinya.
  - Pada dasarnya, relasi adalah hubungan antara dua tabel yang terdiri dari baris
    dan kolom yang menghubungkan data terkait. Selain itu, atribut adalah bagian dari
    tabel yang berisi nilai data, setiap atribut memiliki nama dan tipe data spesifik.
    Selanjutnya, tupel adalah satu set data yang terdiri dari beberapa nilai yang
    terkait dengan kolom-kolom dalam tabel, atau biasa disebut baris/record. Kemudian,
    domain adalah kumpulan nilai-nilai data yang mungkin untuk suatu atribut dan bersifat
    atomik. Di samping itu, degree (derajat) merujuk pada jumlah atribut atau kolom
    dalam sebuah tabel atau relasi. Lebih lanjut, cardinality mengacu pada jumlah
    baris yang terdapat dalam suatu relasi atau hubungan.
- source_sentence: Mengapa keamanan basis data penting dan apa saja ancaman yang dihadapi?
  sentences:
  - Secara sederhana, keamanan basis data penting untuk melindungi data dari akses
    dan modifikasi yang tidak sah. Selain itu, sistem manajemen basis data rentan
    terhadap serangan siber dan penggunaan tidak sah sehingga memerlukan tindakan,
    proses, alat, dan kontrol khusus. Selanjutnya, keamanan basis data menjaga integritas,
    kerahasiaan, dan ketersediaan data.
  - Saya lupa materinya, jadi tidak bisa menjelaskan.
  - Kira-kira event dibuat menggunakan sintaks CREATE EVENT nama_event ON SCHEDULE
    waktu_pelaksanaan DO pernyataan_SQL.
- source_sentence: Apa fungsi JOIN dalam SQL dan jelaskan perbedaan INNER JOIN dengan
    LEFT JOIN.
  sentences:
  - Menurut pemahaman saya, klausa ORDER BY tidak boleh digunakan di dalam subquery,
    ORDER BY hanya dapat digunakan pada pernyataan SELECT luar. Selain itu, klausa
    SELECT pada subquery harus berisi satu nama kolom tunggal atau ekspresi, kecuali
    untuk subquery yang menggunakan EXISTS.
  - Yang saya ingat, backup offline lebih mudah dan lebih aman karena tidak ada aktivitas
    yang mengubah data selama proses backup. Selain itu, backup online memungkinkan
    kontinuitas layanan karena aplikasi tetap dapat digunakan selama backup berlangsung.
    Selanjutnya, backup offline berisiko menyebabkan downtime karena basis data tidak
    dapat diakses selama proses backup.
  - 'Secara umum, iNNER JOIN hanya menampilkan baris yang memiliki nilai yang cocok
    di kedua tabel yang dijoin. Selain itu, lEFT JOIN (LEFT OUTER JOIN) menampilkan
    semua data dari tabel sebelah kiri dan data yang cocok dari tabel sebelah kanan.
    Selanjutnya, pada LEFT JOIN, jika tidak ditemukan kecocokan maka kolom dari tabel
    kanan akan diisi NULL secara otomatis. Kemudian, contoh INNER JOIN: SELECT Mahasiswa.Nim,
    Mahasiswa.Nama, Nilai.KD_MK FROM Mahasiswa INNER JOIN Nilai ON Mahasiswa.NIM =
    Nilai.NIM.'
pipeline_tag: sentence-similarity
library_name: sentence-transformers
metrics:
- pearson_cosine
- spearman_cosine
model-index:
- name: SentenceTransformer based on indobenchmark/indobert-base-p2
  results:
  - task:
      type: semantic-similarity
      name: Semantic Similarity
    dataset:
      name: indobert v2 val
      type: indobert-v2-val
    metrics:
    - type: pearson_cosine
      value: 0.9742126718191965
      name: Pearson Cosine
    - type: spearman_cosine
      value: 0.9713925270342513
      name: Spearman Cosine
---

# SentenceTransformer based on indobenchmark/indobert-base-p2

This is a [sentence-transformers](https://www.SBERT.net) model finetuned from [indobenchmark/indobert-base-p2](https://huggingface.co/indobenchmark/indobert-base-p2). It maps sentences & paragraphs to a 768-dimensional dense vector space and can be used for retrieval.

## Model Details

### Model Description
- **Model Type:** Sentence Transformer
- **Base model:** [indobenchmark/indobert-base-p2](https://huggingface.co/indobenchmark/indobert-base-p2) <!-- at revision 94b4e0a82081fa57f227fcc2024d1ea89b57ac1f -->
- **Maximum Sequence Length:** 512 tokens
- **Output Dimensionality:** 768 dimensions
- **Similarity Function:** Cosine Similarity
- **Supported Modality:** Text
<!-- - **Training Dataset:** Unknown -->
<!-- - **Language:** Unknown -->
<!-- - **License:** Unknown -->

### Model Sources

- **Documentation:** [Sentence Transformers Documentation](https://sbert.net)
- **Repository:** [Sentence Transformers on GitHub](https://github.com/huggingface/sentence-transformers)
- **Hugging Face:** [Sentence Transformers on Hugging Face](https://huggingface.co/models?library=sentence-transformers)

### Full Model Architecture

```
SentenceTransformer(
  (0): Transformer({'transformer_task': 'feature-extraction', 'modality_config': {'text': {'method': 'forward', 'method_output_name': 'last_hidden_state'}}, 'module_output_name': 'token_embeddings', 'architecture': 'BertModel'})
  (1): Pooling({'embedding_dimension': 768, 'pooling_mode': 'mean', 'include_prompt': True})
)
```

## Usage

### Direct Usage (Sentence Transformers)

First install the Sentence Transformers library:

```bash
pip install -U sentence-transformers
```
Then you can load this model and run inference.
```python
from sentence_transformers import SentenceTransformer

# Download from the 🤗 Hub
model = SentenceTransformer("sentence_transformers_model_id")
# Run inference
sentences = [
    'Apa fungsi JOIN dalam SQL dan jelaskan perbedaan INNER JOIN dengan LEFT JOIN.',
    'Secara umum, iNNER JOIN hanya menampilkan baris yang memiliki nilai yang cocok di kedua tabel yang dijoin. Selain itu, lEFT JOIN (LEFT OUTER JOIN) menampilkan semua data dari tabel sebelah kiri dan data yang cocok dari tabel sebelah kanan. Selanjutnya, pada LEFT JOIN, jika tidak ditemukan kecocokan maka kolom dari tabel kanan akan diisi NULL secara otomatis. Kemudian, contoh INNER JOIN: SELECT Mahasiswa.Nim, Mahasiswa.Nama, Nilai.KD_MK FROM Mahasiswa INNER JOIN Nilai ON Mahasiswa.NIM = Nilai.NIM.',
    'Menurut pemahaman saya, klausa ORDER BY tidak boleh digunakan di dalam subquery, ORDER BY hanya dapat digunakan pada pernyataan SELECT luar. Selain itu, klausa SELECT pada subquery harus berisi satu nama kolom tunggal atau ekspresi, kecuali untuk subquery yang menggunakan EXISTS.',
]
embeddings = model.encode(sentences)
print(embeddings.shape)
# [3, 768]

# Get the similarity scores for the embeddings
similarities = model.similarity(embeddings, embeddings)
print(similarities)
# tensor([[1.0000, 0.7422, 0.3119],
#         [0.7422, 1.0000, 0.5494],
#         [0.3119, 0.5494, 1.0000]])
```
<!--
### Direct Usage (Transformers)

<details><summary>Click to see the direct usage in Transformers</summary>

</details>
-->

<!--
### Downstream Usage (Sentence Transformers)

You can finetune this model on your own dataset.

<details><summary>Click to expand</summary>

</details>
-->

<!--
### Out-of-Scope Use

*List how the model may foreseeably be misused and address what users ought not to do with the model.*
-->

## Evaluation

### Metrics

#### Semantic Similarity

* Dataset: `indobert-v2-val`
* Evaluated with [<code>EmbeddingSimilarityEvaluator</code>](https://sbert.net/docs/package_reference/sentence_transformer/evaluation.html#sentence_transformers.sentence_transformer.evaluation.EmbeddingSimilarityEvaluator)

| Metric              | Value      |
|:--------------------|:-----------|
| pearson_cosine      | 0.9742     |
| **spearman_cosine** | **0.9714** |

<!--
## Bias, Risks and Limitations

*What are the known or foreseeable issues stemming from this model? You could also flag here known failure cases or weaknesses of the model.*
-->

<!--
### Recommendations

*What are recommendations with respect to the foreseeable issues? For example, filtering explicit content.*
-->

## Training Details

### Training Dataset

#### Unnamed Dataset

* Size: 800 training samples
* Columns: <code>sentence_0</code>, <code>sentence_1</code>, and <code>label</code>
* Approximate statistics based on the first 100 samples:
  |          | sentence_0                                                                         | sentence_1                                                                          | label                                                          |
  |:---------|:-----------------------------------------------------------------------------------|:------------------------------------------------------------------------------------|:---------------------------------------------------------------|
  | type     | string                                                                             | string                                                                              | float                                                          |
  | modality | text                                                                               | text                                                                                |                                                                |
  | details  | <ul><li>min: 10 tokens</li><li>mean: 17.45 tokens</li><li>max: 35 tokens</li></ul> | <ul><li>min: 11 tokens</li><li>mean: 74.36 tokens</li><li>max: 170 tokens</li></ul> | <ul><li>min: 0.0</li><li>mean: 0.57</li><li>max: 1.0</li></ul> |
* Samples:
  | sentence_0                                                                                                      | sentence_1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | label            |
  |:----------------------------------------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-----------------|
  | <code>Apa itu MySQL dan sebutkan tiga keistimewaannya?</code>                                                   | <code>Secara umum, mySQL bersifat open source sehingga kode sumbernya dapat dilihat, diubah, dan didistribusikan secara bebas. Selain itu, mySQL bersifat multiuser, artinya banyak pengguna dapat mengakses dan mengelola basis data secara bersamaan. Selanjutnya, mySQL mendukung performance tuning untuk mengoptimalkan kinerja melalui pengaturan indeks dan konfigurasi server. Kemudian, mySQL menyimpan data dalam objek bernama tabel yang terdiri atas baris dan kolom. Di samping itu, mySQL pertama kali dikembangkan oleh Michael 'Monty' Widenius, seorang programmer asal Swedia.</code>                             | <code>0.8</code> |
  | <code>Apa itu View dalam MySQL dan apa manfaat utamanya?</code>                                                 | <code>Secara sederhana, view adalah objek basis data yang merepresentasikan subset data dari satu atau lebih tabel, sering disebut tabel virtual. Selain itu, view dibuat menggunakan sintaks CREATE VIEW nama_view AS SELECT kolom FROM nama_tabel WHERE kondisi. Selanjutnya, view tidak menyimpan data aktual, tetapi menyediakan visibilitas yang konsisten terhadap data dari tabel aslinya.</code>                                                                                                                                                                                                                             | <code>0.5</code> |
  | <code>Sebutkan jenis parameter yang digunakan dalam Stored Procedure (IN, OUT, INOUT) beserta fungsinya.</code> | <code>Dapat dijelaskan bahwa parameter IN digunakan untuk parameter input, di mana nilai dikirim ke dalam procedure atau function. Selain itu, parameter OUT digunakan untuk parameter output, di mana nilai dikembalikan dari procedure setelah dieksekusi. Selanjutnya, parameter INOUT adalah parameter yang dapat dikirim sekaligus dikembalikan nilainya. Kemudian, stored Procedure dipanggil menggunakan perintah CALL NamaProcedure(), dengan parameter disesuaikan sesuai jenisnya. Di samping itu, penggunaan parameter yang tepat meningkatkan reusability dan efisiensi Stored Procedure dalam berbagai skenario.</code> | <code>0.9</code> |
* Loss: [<code>CosineSimilarityLoss</code>](https://sbert.net/docs/package_reference/sentence_transformer/losses.html#cosinesimilarityloss) with these parameters:
  ```json
  {
      "loss_fct": "torch.nn.modules.loss.MSELoss",
      "cos_score_transformation": "torch.nn.modules.linear.Identity"
  }
  ```

### Training Hyperparameters
#### Non-Default Hyperparameters

- `per_device_train_batch_size`: 32
- `num_train_epochs`: 4
- `per_device_eval_batch_size`: 32
- `multi_dataset_batch_sampler`: round_robin

#### All Hyperparameters
<details><summary>Click to expand</summary>

- `per_device_train_batch_size`: 32
- `num_train_epochs`: 4
- `max_steps`: -1
- `learning_rate`: 5e-05
- `lr_scheduler_type`: linear
- `lr_scheduler_kwargs`: None
- `warmup_steps`: 0
- `optim`: adamw_torch_fused
- `optim_args`: None
- `weight_decay`: 0.0
- `adam_beta1`: 0.9
- `adam_beta2`: 0.999
- `adam_epsilon`: 1e-08
- `optim_target_modules`: None
- `gradient_accumulation_steps`: 1
- `average_tokens_across_devices`: True
- `max_grad_norm`: 1
- `label_smoothing_factor`: 0.0
- `bf16`: False
- `fp16`: False
- `bf16_full_eval`: False
- `fp16_full_eval`: False
- `tf32`: None
- `gradient_checkpointing`: False
- `gradient_checkpointing_kwargs`: None
- `torch_compile`: False
- `torch_compile_backend`: None
- `torch_compile_mode`: None
- `use_liger_kernel`: False
- `liger_kernel_config`: None
- `use_cache`: False
- `neftune_noise_alpha`: None
- `torch_empty_cache_steps`: None
- `auto_find_batch_size`: False
- `log_on_each_node`: True
- `logging_nan_inf_filter`: True
- `include_num_input_tokens_seen`: no
- `log_level`: passive
- `log_level_replica`: warning
- `disable_tqdm`: False
- `project`: huggingface
- `trackio_space_id`: None
- `trackio_bucket_id`: None
- `trackio_static_space_id`: None
- `per_device_eval_batch_size`: 32
- `prediction_loss_only`: True
- `eval_on_start`: False
- `eval_do_concat_batches`: True
- `eval_use_gather_object`: False
- `eval_accumulation_steps`: None
- `include_for_metrics`: []
- `batch_eval_metrics`: False
- `save_only_model`: False
- `save_on_each_node`: False
- `enable_jit_checkpoint`: False
- `push_to_hub`: False
- `hub_private_repo`: None
- `hub_model_id`: None
- `hub_strategy`: every_save
- `hub_always_push`: False
- `hub_revision`: None
- `load_best_model_at_end`: False
- `ignore_data_skip`: False
- `restore_callback_states_from_checkpoint`: False
- `full_determinism`: False
- `seed`: 42
- `data_seed`: None
- `use_cpu`: False
- `accelerator_config`: {'split_batches': False, 'dispatch_batches': None, 'even_batches': True, 'use_seedable_sampler': True, 'non_blocking': False, 'gradient_accumulation_kwargs': None}
- `parallelism_config`: None
- `dataloader_drop_last`: False
- `dataloader_num_workers`: 0
- `dataloader_pin_memory`: True
- `dataloader_persistent_workers`: False
- `dataloader_prefetch_factor`: None
- `remove_unused_columns`: True
- `label_names`: None
- `train_sampling_strategy`: random
- `length_column_name`: length
- `ddp_find_unused_parameters`: None
- `ddp_bucket_cap_mb`: None
- `ddp_broadcast_buffers`: False
- `ddp_static_graph`: None
- `ddp_backend`: None
- `ddp_timeout`: 1800
- `fsdp`: None
- `fsdp_config`: None
- `deepspeed`: None
- `debug`: []
- `skip_memory_metrics`: True
- `do_predict`: False
- `resume_from_checkpoint`: None
- `warmup_ratio`: None
- `local_rank`: -1
- `prompts`: None
- `batch_sampler`: batch_sampler
- `multi_dataset_batch_sampler`: round_robin
- `router_mapping`: {}
- `learning_rate_mapping`: {}

</details>

### Training Logs
| Epoch | Step | indobert-v2-val_spearman_cosine |
|:-----:|:----:|:-------------------------------:|
| 1.0   | 25   | 0.9515                          |
| 2.0   | 50   | 0.9690                          |
| 3.0   | 75   | 0.9714                          |


### Training Time
- **Training**: 1.4 minutes

### Framework Versions
- Python: 3.12.13
- Sentence Transformers: 5.5.1
- Transformers: 5.10.2
- PyTorch: 2.11.0+cu128
- Accelerate: 1.13.0
- Datasets: 4.0.0
- Tokenizers: 0.22.2

## Citation

### BibTeX

#### Sentence Transformers
```bibtex
@inproceedings{reimers-2019-sentence-bert,
    title = "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks",
    author = "Reimers, Nils and Gurevych, Iryna",
    booktitle = "Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing",
    month = "11",
    year = "2019",
    publisher = "Association for Computational Linguistics",
    url = "https://arxiv.org/abs/1908.10084",
}
```

<!--
## Glossary

*Clearly define terms in order to be accessible across audiences.*
-->

<!--
## Model Card Authors

*Lists the people who create the model card, providing recognition and accountability for the detailed work that goes into its construction.*
-->

<!--
## Model Card Contact

*Provides a way for people who have updates to the Model Card, suggestions, or questions, to contact the Model Card authors.*
-->