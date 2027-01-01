# Verify causal LM training labels by position

[Transformers #52542](https://github.com/huggingface/transformers/issues/52542)
describes EOS targets being masked when the padding token aliases EOS.
The reporter intends to open a PR; this is an independent offline
training-data receipt, not a competing patch or a model evaluation.

Actual Transformers 5.27.1, tokenizers 0.23.3 and NumPy 2.6.0
used an invented local WordLevel vocabulary. No model, external
tokenizer, account, dataset upload, API, GPU or training run was used.
A 24-batch matrix crossed shared/distinct pad and EOS, left/right
padding, three sequence rosters and full/explicit-prompt
supervision. Independently generated padded IDs and attention masks
matched the actual batch in every case. For prompt controls, the
already aligned input labels were explicitly passed to the collator.

The native NumPy collator differed from the separately declared
supervision contract in 16/24 batches: 20 real EOS targets lost and
24 prompt positions unexpectedly supervised. The independent
position-mask control matched every intended position in all
24 batches. This is not a measured improvement in generation or
model quality; actual training semantics must be approved by the
caller, especially shifts, ignore indices and instruction masking.

```sh
python -S -B causal_label_receipt.py approved-batch.json
```

The JSON has rectangular integer arrays `input_ids`, `attention_mask`,
`supervised_mask`, `labels`, and a nonnegative integer `eos_id`.
The first three must come from the independently approved batch
contract, not inferred from delivered labels. Supervised positions
must be attended; the explicit convention here is token ID at each
supervised position and -100 otherwise. This checks pre-shift labels
only, reports counts and up to 30 mismatch positions (not token text),
and never changes source data or trains a model.

[Real NumPy collator captures](causal-label-observed.json).
Replay with the pinned Python packages above and
`HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python causal_label_native.py`.

## Portable trial, no installation

[Download causal-label.pyz](examples/causal-label/causal-label.pyz).
Python 3.10+ only; no NumPy, Transformers, model weights or API.

```sh
python -S -B causal-label.pyz --demo
python -S -B causal-label.pyz approved-batch.json
```

The demo is built from one previously captured native batch and its
independent position-mask control. It shows 3 lost EOS targets and
2 unexpectedly supervised prompt positions for the native output,
then zero inconsistencies for the control. The demo exits zero only
when both expected verdicts occur. The normal CLI exits 1 for a
mismatching input batch and 2 for invalid inputs. It reports evidence
rather than modifying labels, and never trains or executes a model.
The source-only deterministic package SHA-256 is
`d0c79ed2a92fad06a1e4e2a5b79219e05b06564c8380cd68e98f3f10e820ad16`.
Rebuild with `python build_causal_label_trial.py out.pyz`.
