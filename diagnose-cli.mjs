import {readFileSync} from 'node:fs';
import {diagnose} from './diagnose.mjs';

try {
  process.stdout.write(JSON.stringify(diagnose(JSON.parse(readFileSync(0,'utf8'))), null, 2)+'\n');
} catch(error) {
  process.stderr.write(String(error)+'\n');
  process.exitCode=2;
}
