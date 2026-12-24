#!/usr/bin/env python3
# 孕读陪伴 · 日程备忘到点提醒（GitHub Actions 云端版，仅标准库）
# 由 .github/workflows/remind.yml 每 5 分钟调用一次：
#   1) 拉取云端同步数据（peidu_sync_pull）
#   2) 找「今天 10 分钟内到点」或「过去 20 分钟内到点但还没提醒过」的未完成备忘
#   3) 用云端 peidu_remind_claim 领取（与本机任务共用去重，不会重复推送）
#   4) 通过 Server酱 把提醒发到微信
# 目标：在备忘时间前约 10 分钟送达；若某次调度延迟，会在到点后 20 分钟内补发
# 用法：python3 remind.py         正常检查
#       python3 remind.py --test  发一条测试消息
import json, os, sys, ssl, datetime, urllib.request, urllib.parse, urllib.error

BASE = 'https://herecc-companion.app.workbuddy.host'
WKEY = 'wbpk_Sl2UC0XVp1RBjwUfvewH1J_VpEKSulqsygLkezmG61VsdBN0zMMzAu1'
CODE = os.environ.get('PEIDU_CODE', '').strip() or 'PD-3M76-VK36-VGSD'
SENDKEY = os.environ.get('PEIDU_SENDKEY', '').strip()
BOT_TOKEN = os.environ.get('PEIDU_BOT_TOKEN', '').strip()
AHEAD, BEHIND = 10, 20


def urlopen(req, timeout=25):
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.URLError as e:
        if 'CERTIFICATE' in str(e).upper():
            return urllib.request.urlopen(req, timeout=timeout, context=ssl._create_unverified_context())
        raise


def rpc(fn, args):
    req = urllib.request.Request(
        BASE + '/.cloud/database/rest/rpc/' + fn,
        data=json.dumps(args).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'x-wb-webapp-access-key': WKEY, 'Origin': BASE},
        method='POST')
    with urlopen(req) as r:
        return json.loads((r.read().decode('utf-8') or 'null'))


def send(title, desp):
    if not SENDKEY:
        raise RuntimeError('缺少 PEIDU_SENDKEY：请在仓库 Settings → Secrets and variables → Actions 里新增 SERVERCHAN_SENDKEY')
    if os.environ.get('NO_SEND'):
        print('[NO_SEND]', title, '::', desp.replace('\n', ' / '))
        return
    data = urllib.parse.urlencode({'title': title, 'desp': desp}).encode('utf-8')
    req = urllib.request.Request('https://sctapi.ftqq.com/' + SENDKEY + '.send', data=data,
                                 headers={'Content-Type': 'application/x-www-form-urlencoded'}, method='POST')
    with urlopen(req) as r:
        j = json.loads(r.read().decode('utf-8') or '{}')
    if j.get('code') != 0:
        raise RuntimeError('Server酱返回异常: ' + json.dumps(j, ensure_ascii=False)[:200])


def now_cn():
    d = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=8)
    ov = os.environ.get('NOW_HM')
    if ov and len(ov) == 5 and ov[2] == ':':
        d = d.replace(hour=int(ov[:2]), minute=int(ov[3:]))
    return d


def main():
    if '--test' in sys.argv:
        send('✅ 测试：孕读陪伴备忘提醒已连通',
             '如果你在微信里看到这条消息，说明提醒脚本的推送通道正常。\n\n之后会在备忘时间前约 10 分钟把提醒推送到这里。')
        print('测试消息已发送')
        return

    now = now_cn()
    today = now.strftime('%Y-%m-%d')
    tmr = (now + datetime.timedelta(days=1)).strftime('%Y-%m-%d')
    nowmin = now.hour * 60 + now.minute
    state = rpc('peidu_sync_pull', {'p_code': CODE, 'p_token': BOT_TOKEN}) or {}
    memos = state.get('memos') or {}

    cands = []
    for m in (memos.get(today) or []):
        if not m or m.get('done') or not m.get('time'):
            continue
        t = str(m.get('time'))
        if len(t) != 5 or t[2] != ':':
            continue
        hh, mm = int(t[:2]), int(t[3:])
        diff = hh * 60 + mm - nowmin
        if -BEHIND <= diff <= AHEAD:
            cands.append((diff, t, m.get('text', ''), today + '#' + str(m.get('id')), ''))
    # 跨零点：临近零点时顺带照看次日凌晨 00:00–00:10 的备忘
    for m in (memos.get(tmr) or []):
        if not m or m.get('done') or not m.get('time'):
            continue
        t = str(m.get('time'))
        if len(t) != 5 or t[2] != ':':
            continue
        hh, mm = int(t[:2]), int(t[3:])
        if hh != 0:
            continue
        diff = 24 * 60 + hh * 60 + mm - nowmin
        if 0 <= diff <= AHEAD:
            cands.append((diff, t, m.get('text', ''), tmr + '#' + str(m.get('id')), '明天 '))

    if not cands:
        print(today, now.strftime('%H:%M'), '无到点备忘')
        return
    cands.sort(key=lambda x: x[0])

    chosen = cands
    if not os.environ.get('NO_SEND'):
        claimed = set(rpc('peidu_remind_claim', {'p_code': CODE, 'p_keys': [c[3] for c in cands], 'p_token': BOT_TOKEN}) or [])
        chosen = [c for c in cands if c[3] in claimed]
    if not chosen:
        print(today, now.strftime('%H:%M'), '到点备忘均已提醒过')
        return

    def lead(d):
        if d > 0:
            return '还有 %d 分钟' % d
        if d == 0:
            return '现在'
        return '已到点 %d 分钟' % (-d)

    if len(chosen) == 1:
        title = '⏰ %s 备忘提醒（%s）｜孕读陪伴' % (chosen[0][1], lead(chosen[0][0]))
    else:
        title = '⏰ %d 条备忘提醒｜孕读陪伴' % len(chosen)
    desp = '\n'.join('- **%s%s**　%s　_(%s)_' % (c[4], c[1], c[2], lead(c[0])) for c in chosen)
    desp += '\n\n— 来自孕读陪伴 · 日历备忘\n\n打开工作台：' + BASE + '/?sharecode=VJVRLFVB4U'
    try:
        send(title, desp)
    except Exception:
        if not os.environ.get('NO_SEND'):
            try:
                rpc('peidu_remind_release', {'p_code': CODE, 'p_keys': [c[3] for c in chosen], 'p_token': BOT_TOKEN})
            except Exception:
                pass
        raise
    print(today, now.strftime('%H:%M'), '已推送 %d 条：%s' % (len(chosen), ' | '.join(c[1] + ' ' + c[2][:20] for c in chosen)))


if __name__ == '__main__':
    main()
