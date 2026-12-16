import assert from 'node:assert/strict';
import {test} from 'node:test';
import {cases,report} from './probes.mjs';
import {diagnose} from './diagnose.mjs';

test('synthetic localizes each first divergence and passes all controls',()=>{
   for (const row of report()) assert.equal(row.predicted,row.expected,row.id);
});

test('a changed numeric argument can be unobservable under declared formatting',()=>{
   const [,o]=cases().find(([n])=>n==='different_argument_same_display');
   assert.equal(diagnose(o).argumentTextValueChanged,true);
   assert.equal(diagnose(o).first,'none');
});
