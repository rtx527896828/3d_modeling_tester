// Drives an OpenRouter model as a "modeler" (image input supported), saves replies,
// and extracts the Blender Python script from each reply.
import fs from 'node:fs';
import path from 'node:path';
import { OpenRouter } from '@openrouter/sdk';

const ROOT = process.cwd();
const MODEL = process.env.MODEL || 'meta/muse-glimmer-1.5';
const MAXTOK = parseInt(process.env.MAXTOK || '32768', 10);
const EFFORT = process.env.EFFORT || 'high';
const OUT = path.join(ROOT, process.env.OUTDIR || 'openrouter');
const CONV = path.join(OUT, 'conversation.json');
if (!fs.existsSync(OUT)) fs.mkdirSync(OUT, { recursive: true });

const envText = fs.readFileSync(path.join(ROOT, '.env'), 'utf8');
const apiKey = envText.split(/\r?\n/).find(l => l.startsWith('OPENROUTER_API_KEY='))?.split('=').slice(1).join('=').trim().replace(/^"|"$/g, '');
const openrouter = new OpenRouter({ apiKey });

function imgPart(file) {
  const ext = path.extname(file).toLowerCase();
  const mime = ext === '.jpg' || ext === '.jpeg' ? 'image/jpeg' : 'image/png';
  const b64 = fs.readFileSync(file).toString('base64');
  return { type: 'image_url', imageUrl: { url: `data:${mime};base64,${b64}` } };
}

function extractPython(md) {
  const blocks = [];
  const re = /```(?:python|py)\s*\n([\s\S]*?)```/g;
  let m;
  while ((m = re.exec(md)) !== null) blocks.push(m[1]);
  if (blocks.length) return blocks.sort((a, b) => b.length - a.length)[0];
  return null;
}

const [mode, ...rest] = process.argv.slice(2);
let conv = fs.existsSync(CONV) ? JSON.parse(fs.readFileSync(CONV, 'utf8')) : { messages: [], turn: 0 };

if (mode === 'init' || mode === 'inittext' || mode === 'say' || mode === 'sayimg') {
  let content;
  if (mode === 'inittext') {
    const promptFile = rest[0];
    content = fs.readFileSync(promptFile, 'utf8');
  } else if (mode === 'init') {
    const promptFile = rest[0];
    const imgFile = rest[1];
    const text = fs.readFileSync(promptFile, 'utf8');
    content = [{ type: 'text', text }, imgPart(imgFile)];
  } else if (mode === 'say') {
    content = rest.join(' ');
  } else if (mode === 'sayimg') {
    const msg = rest[0];
    const imgFile = rest[1];
    content = [{ type: 'text', text: msg }, imgPart(imgFile)];
  }

  conv.messages.push({ role: 'user', content });
  const turn = conv.turn + 1;
  const respFile = path.join(OUT, `response_${turn}.md`);
  const scriptFile = path.join(OUT, `script_v${turn}.py`);
  const logStream = fs.createWriteStream(respFile, { flags: 'w' });

  const t0 = Date.now();
  const stream = await openrouter.chat.send({
    chatRequest: {
      model: MODEL,
      messages: conv.messages,
      reasoning: { effort: EFFORT },
      maxCompletionTokens: MAXTOK,
      stream: true
    }
  });

  let full = '';
  let reasoning = '';
  let usageInfo = null;
  for await (const chunk of stream) {
    const d = chunk.choices?.[0]?.delta;
    if (d?.reasoning) reasoning += d.reasoning;
    else if (d?.reasoning_details) {
      for (const rd of d.reasoning_details) {
        if (rd?.text) reasoning += rd.text;
        else if (rd?.summary) reasoning += rd.summary;
      }
    }
    if (d?.content) { full += d.content; logStream.write(d.content); }
    if (chunk.usage) usageInfo = chunk.usage;
  }
  logStream.end();
  conv.messages.push({ role: 'assistant', content: full });
  conv.turn = turn;
  fs.writeFileSync(CONV, JSON.stringify(conv, null, 2));
  fs.writeFileSync(path.join(OUT, `reasoning_${turn}.md`), reasoning);

  const py = extractPython(full);
  if (py) fs.writeFileSync(scriptFile, py);
  console.log(JSON.stringify({
    turn,
    seconds: Math.round((Date.now() - t0) / 1000),
    content_chars: full.length,
    reasoning_chars: reasoning.length,
    script: py ? scriptFile : null,
    script_chars: py?.length ?? 0,
    finish: usageInfo ? undefined : 'no-usage',
    usage: usageInfo ?? undefined
  }));
  if (!py) console.log('NO PYTHON BLOCK. First 500 chars:\n' + full.slice(0, 500));
} else {
  console.error('usage: node commander_or.mjs init <prompt.txt> <ref.png> | say "<msg>" | sayimg "<msg>" <img.png>');
  process.exit(1);
}
