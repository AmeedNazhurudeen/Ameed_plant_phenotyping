# Junction labels (self-made, NOT ground truth)
Made with AI assistance (Claude), 13 leaf-stem junction sites on P2-P5 (9 train, 4 held-out test; ALL = both, used for the final model).
Method: fit stalk centre-line per site; stem = horizontal distance <= 2.5 cm; leaf = 4-12 cm; 1.5 cm margin left unlabelled.
Code: pipeline/make_junction_labels.py. Evaluation: pipeline/eval_junction.py -> results/reports/junction_test{A,B,C}.json.
Results: held-out junction sites stem IoU 0.743 -> 0.792; unsure points per scan down 30-55%;
LOSO on original hand labels 0.7015 -> ~0.681 stem IoU (convention difference). Reported Test 1/Test 2 numbers still use ORIGINAL labels only.
Model without these labels: results/model/et_model_hand_labels_only.joblib. Switch off: CONFIG["junction_labels"]=False in step3.
