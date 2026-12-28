import test from 'node:test';
import assert from 'node:assert/strict';
import {copyInt64Column,nullableDecimalStrings} from './arrow_int64_exact.mjs';
const fixture=values=>({type:{typeId:2,bitWidth:64,isSigned:true},length:values.length,[Symbol.iterator]:()=>values[Symbol.iterator]()});
test('null and real zero remain distinct, signed extremes exact and output independent',()=>{
 const input=[9007199254740993n,null,0n,-(1n<<63n),(1n<<63n)-1n];
 const c=copyInt64Column(fixture(input));
 assert.deepEqual([...c.values],[input[0],0n,0n,input[3],input[4]]);
 assert.deepEqual([...c.validity],[0b11101]);
 assert.deepEqual(nullableDecimalStrings(c),['9007199254740993',null,'0','-9223372036854775808','9223372036854775807']);
 c.values[0]=4n;assert.equal(input[0],9007199254740993n);
 assert.deepEqual(nullableDecimalStrings(copyInt64Column(fixture([]))),[]);
});
test('strict type, exact BigInt, length and budget controls',()=>{
 assert.throws(()=>copyInt64Column(fixture([1])));
 assert.throws(()=>copyInt64Column(fixture([1n<<63n])));
 assert.throws(()=>copyInt64Column({...fixture([1n]),length:0}));
 assert.throws(()=>copyInt64Column({...fixture([1n]),length:2}));
 assert.throws(()=>copyInt64Column({...fixture([1n]),type:{typeId:2,bitWidth:64,isSigned:false}}));
 assert.throws(()=>copyInt64Column(fixture([1n]),{maxRows:0}));
 assert.throws(()=>nullableDecimalStrings({values:new BigInt64Array(2),validity:new Uint8Array(0),length:2}));
});
