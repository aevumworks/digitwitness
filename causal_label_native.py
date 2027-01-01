"""Actual offline NumPy collator with an invented local tokenizer/vocabulary."""
import json
import numpy as np
import transformers
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from transformers import PreTrainedTokenizerFast,DataCollatorForLanguageModeling
from causal_label_receipt import review

def replay():
    rows=[]
    for shared in [False,True]:
     for side in ['left','right']:
      backend=Tokenizer(WordLevel({'<unk>':0,'<eos>':1,'hello':2,'world':3,'<pad>':4},unk_token='<unk>'))
      tok=PreTrainedTokenizerFast(tokenizer_object=backend,unk_token='<unk>',eos_token='<eos>',pad_token='<eos>' if shared else '<pad>')
      tok.padding_side=side
      c=DataCollatorForLanguageModeling(tok,mlm=False,return_tensors='np')
      for n,seqs in enumerate([[[2,1,3,1],[2,1]],[[2,3,1],[3,2,1]],[[2,3,2,3],[3,2,3]]]):
       for prompt in [False,True]:
        width=max(map(len,seqs));ids=[];mask=[];sup=[]
        for seq in seqs:
          extra=width-len(seq)
          ownership=[0 if prompt and i==0 else 1 for i in range(len(seq))]
          filler=[tok.pad_token_id]*extra
          ids.append(filler+seq if side=='left' else seq+filler)
          mask.append([0]*extra+[1]*len(seq) if side=='left' else [1]*len(seq)+[0]*extra)
          sup.append([0]*extra+ownership if side=='left' else ownership+[0]*extra)
        expected=[[t if s else -100 for t,s in zip(seq,own)] for seq,own in zip(ids,sup)]
        if prompt:
          features=[{'input_ids':a,'attention_mask':b,'labels':c} for a,b,c in zip(ids,mask,expected)]
        else:features=[{'input_ids':a,'attention_mask':[1]*len(a)} for a in seqs]
        observed=c(features)
        assert observed['input_ids'].tolist()==ids and observed['attention_mask'].tolist()==mask
        native=observed['labels'].tolist()
        control=np.where(np.asarray(sup)==1,np.asarray(ids),-100).tolist()
        assert control==expected
        r=review(ids,mask,sup,native,1);k=review(ids,mask,sup,control,1);assert k['matches']
        rows.append({'shared_pad_eos':shared,'padding_side':side,'roster':n,'explicit_prompt_mask':prompt,
                    'input_ids':ids,'attention_mask':mask,'supervised_mask':sup,'native_labels':native,'control_labels':control,'native_review':r})
    return {'transformers':transformers.__version__,'numpy':np.__version__,'rows':rows}
if __name__=='__main__':print(json.dumps(replay(),indent=2))
