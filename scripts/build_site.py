"""Build the public website in docs/ (served by GitHub Pages) from the generated page in analysis/.

The analysis/*.html files are written for Claude's artifact viewer, which supplies the <!doctype>, <head> and a
small reset when it publishes. This script adds those so the pages stand alone, swaps any artifact links for relative
links, and adds the "last updated" line. It also writes docs/feed.xml, an Atom feed of the page's corrections and
updates (analysis/changes.json), so readers can follow changes in a feed reader.

Settings live in site_config.json (contact for corrections, optional public URL).
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preview_diff import switchable  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs')
PAGES = [
    # source, output, artifact URL that other pages use to link to it, description for link previews
    ('eldora_spending.html', 'index.html', 'https://claude.ai/artifact/Y4wMfdqjojbxu6PBCwTLpn',
     'What the Town of Nederland has paid toward the Eldora Mountain Resort acquisition, where the money comes from, '
     'and how every Board of Trustees vote on the purchase went, drawn from Town records.'),
    ('opinion.html', 'opinion.html', 'https://eldorarecord.org/opinion.html',
     "Dallas Masters's opinions on the Town of Nederland's Eldora Mountain Resort purchase, kept separate from the "
     'Eldora Record, which is drawn only from Town records and official sources.'),
    ('cliffs_notes.html', 'cliffs-notes.html', 'https://eldorarecord.org/cliffs-notes.html',
     "The Eldora Deal Cliffs Notes: Dallas Masters's plain-language account, in order, of Nederland's Eldora Mountain "
     'Resort acquisition, its costs, and what he thinks happens if the deal fails.'),
    ('resolution.html', 'resolution.html', 'https://eldorarecord.org/resolution.html',
     "Nederland's Resolution 2026-31 on Eldora Mountain Resort acquisition spending, as adopted Nov. 17, 2026, with "
     "deadlines, a cost ceiling, and budget and accounting requirements, and Dallas Masters's proposed amendments and "
     'original draft.'),
    ('bond_model.html', 'bond_model.html', 'https://eldorarecord.org/bond_model.html',
     "Dallas Masters's computer model of the Eldora bond deal: the chance that any leftover resort money would reach the Town of Nederland, and what changes it."),
    ('bond_model_scenarios.html', 'bond_model_scenarios.html', 'https://eldorarecord.org/bond_model_scenarios.html',
     "What higher interest, donations, optional capital projects, or a lower price would do to Nederland's chance of getting money from Eldora Mountain Resort."),
    ('bond_model_risks.html', 'bond_model_risks.html', 'https://eldorarecord.org/bond_model_risks.html',
     "Who would own Eldora Mountain Resort if the resort can't pay its bonds, what investors could do, and how the seller's bonds would grow."),
    ('bond_model_price.html', 'bond_model_price.html', 'https://eldorarecord.org/bond_model_price.html',
     "What price for Eldora Mountain Resort would pass four tests of a good deal for Nederland, by Dallas Masters's estimate."),
    ('bond_model_method.html', 'bond_model_method.html', 'https://eldorarecord.org/bond_model_method.html',
     'How the Eldora bond model works: the order of payments, every main assumption and its source, tests, and limits.'),
    ('bond_model_updates.html', 'bond_model_updates.html', 'https://eldorarecord.org/bond_model_updates.html',
     'Versions, corrections, and new information for the Eldora bond model.'),
    ('citizen_plan.html', 'citizen-plan.html', 'https://eldorarecord.org/citizen-plan.html',
     "The Citizen Plan for Nederland's Budget Crisis: a proposal from residents to pay the Eldora acquisition costs "
     "and balance the Town's 2027 budget, using the least money from the Town's other funds."),
    ('citizen_plan_summary.html', 'citizen-plan-summary.html', 'https://eldorarecord.org/citizen-plan-summary.html',
     "A one-page summary of the Citizen Plan for Nederland's Budget Crisis, a proposal from residents to pay the "
     "Eldora acquisition costs and balance the Town's 2027 budget."),
    ('citizen_plan_actions.html', 'citizen-plan-actions.html', 'https://eldorarecord.org/citizen-plan-actions.html',
     "What Nederland's Board of Trustees and Downtown Development Authority board each need to do, and when, to put "
     "the Citizen Plan for the 2027 budget into effect, with proposed motions, resolutions, and budget worksheets."),
    ('citizen_plan_dda.html', 'citizen-plan-dda.html', 'https://eldorarecord.org/citizen-plan-dda.html',
     "The Citizen Plan's proposed 2027 budget for Nederland's Downtown Development Authority: paying current Town costs "
     "that serve downtown, including the Visitor Center, instead of a transfer to the Town."),
    ('citizen_plan_sheriff.html', 'citizen-plan-sheriff.html', 'https://eldorarecord.org/citizen-plan-sheriff.html',
     "Nederland's Sheriff contract with Boulder County: what it costs, the options to reduce it, and the evidence behind "
     "the Citizen Plan's proposal."),
    ('citizen_plan_dda_loans.html', 'citizen-plan-dda-loans.html', 'https://eldorarecord.org/citizen-plan-dda-loans.html',
     "How Nederland's Downtown Development Authority has borrowed, the debt its voters approved, and what that means "
     "for loans between Town funds."),
    ('citizen_plan_land.html', 'citizen-plan-land.html', 'https://eldorarecord.org/citizen-plan-land.html',
     "Which Town of Nederland land could be sold without a vote, and why most Town land can't be."),
    ('citizen_plan_savings.html', 'citizen-plan-savings.html', 'https://eldorarecord.org/citizen-plan-savings.html',
     "The Citizen Plan's General Fund line-item savings for 2027, line by line, with what each line spent before."),
    ('citizen_plan_res_loans.html', 'citizen-plan-res-loans.html', 'https://eldorarecord.org/citizen-plan-res-loans.html',
     "Proposed resolution authorizing inter-fund loans from the Community Center, Sewer, and Water funds to Nederland's General Fund, prepared by residents for the Citizen Plan."),
    ('citizen_plan_res_hold.html', 'citizen-plan-res-hold.html', 'https://eldorarecord.org/citizen-plan-res-hold.html',
     'Proposed resolution holding Eldora acquisition payments until the Board of Trustees approves each in public, prepared by residents for the Citizen Plan.'),
    ('citizen_plan_res_dda_agreement.html', 'citizen-plan-res-dda-agreement.html', 'https://eldorarecord.org/citizen-plan-res-dda-agreement.html',
     "Proposed resolution approving a cost agreement with Nederland's Downtown Development Authority, prepared by residents for the Citizen Plan."),
    ('citizen_plan_res_repay.html', 'citizen-plan-res-repay.html', 'https://eldorarecord.org/citizen-plan-res-repay.html',
     "Proposed resolution promising to repay any transfers to Nederland's General Fund, prepared by residents for the Citizen Plan."),
    ('citizen_plan_res_spending_rule.html', 'citizen-plan-res-spending-rule.html', 'https://eldorarecord.org/citizen-plan-res-spending-rule.html',
     'Proposed resolution limiting General Fund spending until transfers are repaid, prepared by residents for the Citizen Plan.'),
    ('citizen_plan_ord_transfers.html', 'citizen-plan-ord-transfers.html', 'https://eldorarecord.org/citizen-plan-ord-transfers.html',
     "Proposed ordinance requiring Nederland's General Fund to repay any inter-fund transfers and limiting its spending until they are repaid, prepared by residents for the Citizen Plan."),
    ('citizen_plan_steps_trustees.html', 'citizen-plan-steps-trustees.html', 'https://eldorarecord.org/citizen-plan-steps-trustees.html',
     "Step-by-step actions and read-aloud motions for Nederland's Board of Trustees to put the Citizen Plan for the 2027 budget into effect."),
    ('citizen_plan_steps_dda.html', 'citizen-plan-steps-dda.html', 'https://eldorarecord.org/citizen-plan-steps-dda.html',
     "Step-by-step actions and read-aloud motions for Nederland's Downtown Development Authority board to put the Citizen Plan into effect."),
    ('citizen_plan_worksheets.html', 'citizen-plan-worksheets.html', 'https://eldorarecord.org/citizen-plan-worksheets.html',
     "The Citizen Plan's 2027 budget worksheets for Nederland, sheet by sheet, with the General Fund, inter-fund loans, Community Center, Sewer, Water, and DDA."),
    ('citizen_plan_objection.html', 'citizen-plan-objection.html', 'https://eldorarecord.org/citizen-plan-objection.html',
     "A Nederland resident's formal objection to the proposed 2027 Town budget, and how residents can file their own before the Dec. 15, 2026, vote."),
    ('citizen_plan_dec15.html', 'citizen-plan-dec15.html', 'https://eldorarecord.org/citizen-plan-dec15.html',
     "The issues in Nederland staff's 2027 Town budget that need to be resolved before the Board of Trustees' Dec. 15, 2026, budget vote."),
    ('citizen_plan_errors.html', 'citizen-plan-errors.html', 'https://eldorarecord.org/citizen-plan-errors.html',
     "Errors in Nederland staff's 2027 Town budget and DDA budget, each checked against the Dec. 8 and Dec. 9 packets with page links."),
    ('citizen_plan_research.html', 'citizen-plan-research.html', 'https://eldorarecord.org/citizen-plan-research.html',
     "Research behind the Citizen Plan: reports by Nederland residents on the Water, Sewer, and Community Center Funds, the General Fund's cash in 2027, ARPA money, and the Sheriff contract."),
    ('citizen_plan_research_water.html', 'citizen-plan-research-water.html', 'https://eldorarecord.org/citizen-plan-research-water.html',
     "Research on Nederland's Water Fund: its cash, the voter-dedicated sales tax, and how much could be moved to the General Fund under each reading."),
    ('citizen_plan_research_sewer.html', 'citizen-plan-research-sewer.html', 'https://eldorarecord.org/citizen-plan-research-sewer.html',
     "Research on Nederland's Sewer Fund: its cash, loan covenant, the Town's draft sewer plan, and a $600,000 inter-fund loan."),
    ('citizen_plan_research_community_center.html', 'citizen-plan-research-community-center.html', 'https://eldorarecord.org/citizen-plan-research-community-center.html',
     "Research on Nederland's Community Center Fund: its balance, where it came from, and a $750,000 inter-fund loan."),
    ('citizen_plan_research_cash_timing.html', 'citizen-plan-research-cash-timing.html', 'https://eldorarecord.org/citizen-plan-research-cash-timing.html',
     "Research on when Nederland's General Fund needs other funds' pooled cash in 2027, month by month."),
    ('citizen_plan_research_arpa.html', 'citizen-plan-research-arpa.html', 'https://eldorarecord.org/citizen-plan-research-arpa.html',
     'Research on why Nederland will likely return about $138,000 of federal ARPA money.'),
]
# Addresses from earlier versions of the site that now forward to the combined page
REDIRECTS = {'spending.html': 'index.html', 'faq.html': 'cliffs-notes.html', 'follow-the-money.html': 'citizen-plan.html', 'citizen-plan-research-sheriff.html': 'citizen-plan-sheriff.html'}   # follow-the-money taken down Dec. 3, 2026, for revision   # the FAQ was retired Nov. 24, 2026
# The artifact viewer's skeleton reset, reproduced so the pages look the same off claude.ai
RESET = ('<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);'
         'padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font:14px/1.5 system-ui,-apple-system,'
         '"Segoe UI",Roboto,sans-serif;background:#fafafa}img{max-width:100%}[hidden]{display:none!important}</style>')


FEED = 'feed.xml'
FEED_TITLE = "Nederland Eldora Record: corrections and updates"


def first_sentence(text, limit=140):
    plain = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', text)).split())
    m = re.match(r'(.+?[.!?])(\s|$)', plain)
    s = m.group(1) if m else plain
    return s if len(s) <= limit else s[:limit - 1].rsplit(' ', 1)[0] + '\u2026'


def feed(cfg):
    """Atom feed of analysis/changes.json, newest first. Each entry's id is its date and its order among that date's
    entries (entries are only ever appended), so editing an entry's text doesn't make it look new."""
    site = cfg.get('base_url', 'https://eldorarecord.org/').rstrip('/') + '/'
    entries = json.load(open(os.path.join(ROOT, 'analysis', 'changes.json')))
    seq, items = {}, []
    for c in entries:
        seq[c['date']] = seq.get(c['date'], 0) + 1
        items.append((c['date'], seq[c['date']], c))
    items.sort(key=lambda x: (x[0], x[1]), reverse=True)
    esc = html.escape
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<feed xmlns="http://www.w3.org/2005/Atom">',
           f'  <title>{esc(FEED_TITLE)}</title>',
           f'  <subtitle>Corrections and updates to {esc(site)}, an independent compilation of Town of Nederland '
           'records on the Eldora Mountain Resort acquisition.</subtitle>',
           f'  <link rel="alternate" type="text/html" href="{esc(site)}"/>',
           f'  <link rel="self" type="application/atom+xml" href="{esc(site + FEED)}"/>',
           f'  <id>{esc(site + FEED)}</id>',
           f'  <updated>{items[0][0]}T00:00:00Z</updated>' if items else '',
           f'  <author><name>Dallas Masters</name><uri>{esc(site)}</uri></author>']
    for day, n, c in items:
        title = f"{c['type']}: {c.get('headline') or first_sentence(c['text'])}"
        body = re.sub(r'href="#', f'href="{site}#', c['text'])   # page anchors become full links
        out += ['  <entry>',
                f'    <title>{esc(title)}</title>',
                f'    <id>{esc(site)}#change-{day}-{n}</id>',
                f'    <link rel="alternate" type="text/html" href="{esc(site)}#changes"/>',
                f'    <updated>{day}T00:00:00Z</updated>',
                f'    <content type="html">{esc(body)}</content>',
                '  </entry>']
    out.append('</feed>')
    with open(os.path.join(OUT, FEED), 'w') as f:
        f.write('\n'.join(x for x in out if x) + '\n')
    return len(items)


def config():
    path = os.path.join(ROOT, 'site_config.json')
    return json.load(open(path)) if os.path.exists(path) else {}


# Site-wide reading rules (user, Dec. 6, 2026): one text size for body text; short collapsed sections shown open;
# every "Sources" section collapsed.
ONE_SIZE = ('<style>'
    'body :where(p,li,td,th,dd,dt,figcaption,summary,small,span,a,b,strong,em,i,label,code,ul,ol,dl,table,thead,tbody,tfoot,'
    'tr,caption,div,section,figure,blockquote,details,nav,footer,header,main,article,aside,button,abbr,sup,sub,mark,ins,del,'
    'time,cite,q,dfn,var,kbd,samp,s,u)'
    ':not(.stack *,.hb *,.cbar *,.cmp *,.bc-legend *,.bc-tip *,.bc-legend,.bc-tip,svg *,.big strong,.fact b,.fig b)'
    '{font-size:inherit!important}'
    'body :where(.eyebrow,.byline,.sub,.note,.updated,thead th,.lede,.lead){font-size:inherit!important}'
    'body :where(h2){font-size:1.3em!important}body :where(h3){font-size:1.12em!important}body :where(h4,h5,h6){font-size:1em!important}'
    '</style>')
SHORT_WORDS = 250
# Pages with a PDF version of themselves: a link goes under the title (user, Dec. 6, 2026)
PDF_OF = {'citizen-plan.html': 'citizen-plan-kit/plan.pdf', 'citizen-plan-summary.html': 'citizen-plan-kit/summary.pdf',
          'citizen-plan-actions.html': 'citizen-plan-kit/actions.pdf', 'citizen-plan-dda.html': 'citizen-plan-kit/dda.pdf', 'citizen-plan-dda-loans.html': 'citizen-plan-kit/dda-loans.pdf',
          'citizen-plan-land.html': 'citizen-plan-kit/land.pdf', 'citizen-plan-savings.html': 'citizen-plan-kit/savings.pdf',
          'citizen-plan-sheriff.html': 'citizen-plan-kit/sheriff.pdf',
          'citizen-plan-errors.html': 'citizen-plan-kit/errors.pdf', 'citizen-plan-dec15.html': 'citizen-plan-kit/dec15.pdf'}

# Pages with no earlier version to compare say they're new (user, Dec. 6). The Dec. 6 pages have had change bars
# since Dec. 7, so only pages added since then carry the note.
NEW_PAGES = {'citizen-plan-objection.html': 'New Dec. 13, 2026.', 'citizen-plan-dec15.html': 'New Dec. 13, 2026.', 'citizen-plan-research.html': 'New Dec. 13, 2026.', 'citizen-plan-research-water.html': 'New Dec. 13, 2026.', 'citizen-plan-research-sewer.html': 'New Dec. 13, 2026.', 'citizen-plan-research-community-center.html': 'New Dec. 13, 2026.', 'citizen-plan-research-cash-timing.html': 'New Dec. 13, 2026.', 'citizen-plan-research-arpa.html': 'New Dec. 13, 2026.'}


def new_note(body, out):
    if out not in NEW_PAGES:
        return body
    m = re.search(r'</h1>', body)
    return body if not m else body[:m.end()] + f'\n<p class="updated">{NEW_PAGES[out]}</p>' + body[m.end():]


def pdf_link(body, out):
    pdf = PDF_OF.get(out)
    if not pdf or not os.path.exists(os.path.join(OUT, pdf)):
        return body
    m = re.search(r'</h1>.*?</p>', body, re.S)   # after the byline under the title
    k = m.end() if m else body.find('</h1>') + 5
    return body[:k] + f'\n<p class="pdf-link"><a href="{pdf}">PDF version</a></p>' + body[k:]

def _details_spans(body):
    """Yield (start, summary_end, close_start, end, summary_text) for top-level-or-nested <details> blocks."""
    out = []
    for m in re.finditer(r'<details\b[^>]*>\s*<summary\b[^>]*>(.*?)</summary>', body, re.S):
        i = m.end(); depth = 1; j = None
        for mm in re.finditer(r'<details\b|</details>', body[i:]):
            depth += 1 if mm.group(0).startswith('<details') else -1
            if depth == 0:
                j = i + mm.start(); break
        if j is not None:
            out.append((m.start(), m.end(), j, j + len('</details>'), re.sub(r'<[^>]+>', '', m.group(1)).strip()))
    return out

def reading_rules(body):
    # 1. open short collapsed sections (no nested details, not Sources)
    for s, se, cs, e, summ in sorted(_details_spans(body), reverse=True):
        inner = body[se:cs]
        if '<details' in inner or summ.lower().startswith('source'):
            continue
        if len(re.sub(r'<[^>]+>', ' ', inner).split()) < SHORT_WORDS:
            body = body[:s] + f'<h3>{summ}</h3>' + inner + body[e:]
    # 2. collapse "Sources" headings and the content up to the next heading of the same or higher level
    def wrap(m):
        lvl = int(m.group(1)); rest = m.group(4)
        stop = re.search(r'<h[1-%d]\b|<footer\b|</main>' % lvl, rest)
        k = stop.start() if stop else len(rest)
        hid = re.search(r'\bid="([^"]+)"', m.group(2))   # keep the heading's id so links to it still work
        idattr = f' id="{hid.group(1)}"' if hid else ''
        return f'<details class="sources"{idattr}><summary>{m.group(3)}</summary>{rest[:k]}</details>' + rest[k:]
    body = re.sub(r'<h([23])\b([^>]*)>\s*(Sources?)\s*</h\1>(.*)', wrap, body, count=1, flags=re.S)
    # 3. collapse "Sources: ..." notes
    body = re.sub(r'<p class="note">\s*(Sources?):\s*(.*?)</p>',
                  r'<details class="sources"><summary>\1</summary><p class="note">\2</p></details>', body, flags=re.S)
    return body


def build(src, out, desc, cfg):
    body = open(os.path.join(ROOT, 'analysis', src)).read()
    # "Show what changed" bar: marks against the version before the latest major update (private/)
    body = switchable(body, src)
    body = reading_rules(body)
    body = pdf_link(body, out)
    body = new_note(body, out)
    title = re.search(r'<title>(.*?)</title>', body).group(1)
    for _, other_out, url, _ in PAGES:
        body = body.replace(url, other_out)
    body = body.replace('https://eldorarecord.org/faq.html', 'cliffs-notes.html')   # retired page
    # links between our own pages open in the same tab on the website
    body = re.sub(r'<a href="(index|spending)\.html" target="_blank" rel="noopener">', r'<a href="\1.html">', body)
    style = ('<style>.updated{margin:0;font-size:13px;color:var(--muted)}'
             '.contact{margin-top:6px}</style>')
    if cfg.get('contact'):
        addr = html.escape(cfg['contact'])
        body = body.replace('</footer>', f' <span class="contact">Corrections: <a href="mailto:{addr}">{addr}</a></span></footer>', 1)
    head = [f'<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
            f'<meta name="description" content="{html.escape(desc)}">',
            f'<meta property="og:title" content="{html.escape(title)}">',
            f'<meta property="og:description" content="{html.escape(desc)}">',
            '<meta property="og:type" content="article">',
            f'<link rel="alternate" type="application/atom+xml" title="{html.escape(FEED_TITLE)}" href="{FEED}">']
    if cfg.get('base_url'):
        url = cfg['base_url'].rstrip('/') + '/' + ('' if out == 'index.html' else out)
        head += [f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">']
        plan_page = out.startswith('citizen-plan')   # the plan pages have their own card (make_plan_preview.py)
        card = 'citizen-plan-preview.png' if plan_page and os.path.exists(os.path.join(OUT, 'citizen-plan-preview.png')) else 'preview.png'
        if out == 'follow-the-money.html' and os.path.exists(os.path.join(OUT, 'follow-the-money-preview.png')):
            card = 'follow-the-money-preview.png'   # made from the chart's last step
        if os.path.exists(os.path.join(OUT, card)):   # social-card image, made by make_preview.py
            img = cfg['base_url'].rstrip('/') + '/' + card
            head += [f'<meta property="og:image" content="{img}">',
                     '<meta property="og:image:width" content="1200">',
                     '<meta property="og:image:height" content="630">',
                     ('<meta property="og:image:alt" content="Eldora: follow the money. A dot chart, every $25,000 as a dot, of '
                      'each Town fund\'s share of pooled cash and the Eldora firms, with staff\'s 2027 budget beside the Citizen Plan: '
                      'firms paid $2.71 million and $2.47 million, General Fund left with $277,000 and $455,000. At eldorarecord.org.">')
                     if card == 'follow-the-money-preview.png' else
                     ('<meta property="og:image:alt" content="Citizen Plan for Nederland\'s Budget Crisis. A line chart of the General '
                      'Fund balance from 2027 through 2031: about +$1.35 million under the Citizen Plan and about -$0.8 million '
                      'under staff\'s proposed budget. A proposal from residents at eldorarecord.org.">') if card != 'preview.png' else
                     '<meta property="og:image:alt" content="Nederland\'s Eldora acquisition: summary, costs, and where '
                     'the money is coming from. Independent citizen research at eldorarecord.org.">',
                     '<meta name="twitter:card" content="summary_large_image">',
                     f'<meta name="twitter:image" content="{img}">']
    page = ('<!doctype html>\n<html lang="en">\n<head>\n' + '\n'.join(head) + '\n' + RESET + style + ONE_SIZE +
            '\n</head>\n<body>\n' + body + '\n</body>\n</html>\n')
    with open(os.path.join(OUT, out), 'w') as f:
        f.write(page)
    return title


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, '.nojekyll'), 'w').close()  # serve files as-is, no Jekyll processing
    cfg = config()
    for src, out, _, desc in PAGES:
        if not os.path.exists(os.path.join(ROOT, 'analysis', src)):
            print(f'docs/{out}: skipped (no analysis/{src} yet)'); continue
        print(f'docs/{out}: {build(src, out, desc, cfg)}')
    print(f'docs/{FEED}: {feed(cfg)} entries')
    for old, new in REDIRECTS.items():
        with open(os.path.join(OUT, old), 'w') as f:
            f.write(f'<!doctype html>\n<meta charset="utf-8">\n<title>Moved</title>\n'
                    f'<meta http-equiv="refresh" content="0; url={new}">\n<link rel="canonical" href="{new}">\n'
                    f'<p>This page has moved to <a href="{new}">{new}</a>.</p>\n')
        print(f'docs/{old}: redirect to {new}')
    if cfg.get('base_url'):
        domain = re.sub(r'^https?://', '', cfg['base_url']).split('/')[0]
        if not domain.endswith('github.io'):
            open(os.path.join(OUT, 'CNAME'), 'w').write(domain + '\n')
