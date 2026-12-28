// A bounded copy of a plain Apache Arrow JS signed Int64 vector.
// The vector type check uses the public Arrow Int type ID and metadata.
export function copyInt64Column(vector,{maxRows=1_000_000}={}){
 if(!Number.isSafeInteger(maxRows)||maxRows<0||maxRows>1_000_000)throw TypeError('invalid row budget');
 if(vector?.type?.typeId!==2||vector.type.bitWidth!==64||vector.type.isSigned!==true||
    !Number.isSafeInteger(vector.length)||vector.length<0||vector.length>maxRows||
    typeof vector[Symbol.iterator]!=='function')throw TypeError('expected bounded signed Int64 vector');
 const values=new BigInt64Array(vector.length),validity=new Uint8Array(Math.ceil(vector.length/8));
 let i=0;
 for(const x of vector){
  if(i>=values.length)throw TypeError('iterator exceeds declared length');
  if(x!==null){
   if(typeof x!=='bigint'||x<-(1n<<63n)||x>(1n<<63n)-1n)throw TypeError('invalid exact Int64 value');
   values[i]=x;validity[i>>3]|=1<<(i&7);
  }
  i++;
 }
 if(i!==values.length)throw TypeError('iterator shorter than declared length');
 return {values,validity,length:i};
}
export function nullableDecimalStrings(column){
 if(!(column?.values instanceof BigInt64Array)||!(column.validity instanceof Uint8Array)||
    column.length!==column.values.length||column.length>1_000_000||
    column.validity.length!==Math.ceil(column.length/8))throw TypeError('invalid copy');
 return Array.from(column.values,(v,i)=>(column.validity[i>>3]&(1<<(i&7)))?v.toString():null);
}
