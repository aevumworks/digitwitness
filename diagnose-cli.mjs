import {readFileSync} from 'node:fs';
import {diagnose} from './diagnose.mjs';

const usage = `Usage: node diagnose-cli.mjs [FILE|-]
Read one UTF-8 JSON observation from FILE or standard input.
Try: node diagnose-cli.mjs examples/rounded-integer.json
Read "first" for the earliest observed difference; exit 2 means invalid input.`;

const args = process.argv.slice(2);
if (args.length === 1 && ['-h', '--help'].includes(args[0])) {
  console.log(usage);
} else if (args.length > 1 || (args[0]?.startsWith('-') && args[0] !== '-') ||
           ((!args.length || args[0] === '-') && process.stdin.isTTY)) {
  console.error(usage);
  process.exitCode = 2;
} else {
  try {
    const source = !args.length || args[0] === '-' ? 0 : args[0];
    const json = readFileSync(source, 'utf8').replace(/^\uFEFF/u, '');
    if (!json.trim()) throw new Error(usage);
    process.stdout.write(JSON.stringify(diagnose(JSON.parse(json)), null, 2) + '\n');
  } catch (error) {
    console.error(String(error));
    process.exitCode = 2;
  }
}
