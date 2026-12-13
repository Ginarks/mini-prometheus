import sys
sys.path.insert(0, '.')
import mini

mini.init_db()
print('MODEL:', mini.MODEL)
print('remember:', mini.remember('fact', 'test-key', 'mini-prometheus works'))
print('recall:', mini.recall('mini'))
tool_block = mini.TB
print('dispatch:', mini.dispatch(tool_block + ' run echo hello-from-mini'))
print('dispatch2:', mini.dispatch(tool_block + ' remember fact | k2 | persisted'))
print('load:', mini.load_history())
msgs = [
    {'role': 'system', 'content': mini.SYSTEM},
    {'role': 'user', 'content': 'Say hello in one short sentence.'},
]
print('LIVE:', mini.ollama_chat(msgs, stream=False).strip()[:200])