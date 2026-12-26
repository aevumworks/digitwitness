// Keep one explicit Python executable for repository replay tests.
import {spawnSync} from 'node:child_process';
export function pythonRun(args, options={}) {
  const bin=process.env.DIGITWITNESS_PYTHON || 'python3';
  const prefix=process.env.DIGITWITNESS_OFFLINE==='1'?['-S','-B']:[];
  return spawnSync(bin,[...prefix,...args],options);
}
