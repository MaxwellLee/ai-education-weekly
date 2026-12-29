#!/usr/bin/env python3
"""Build a static weekly with independent issue snapshots and one shared catalog."""
from pathlib import Path
import json,html,argparse
import render_helpers as H
from shenzhen import render_shenzhen
from industry import render_industry
ROOT=Path(__file__).resolve().parent
E=H.esc

def tags(values):return '<div class="tag-list">'+''.join(f'<span class="pill neutral">{E(v)}</span>' for v in dict.fromkeys(values) if v)+'</div>'
def section(kicker,title,body,note='',id=''):
 return f'<section class="section" id="{E(id)}"><div class="section-head"><div><p class="section-kicker">{E(kicker)}</p><h2>{E(title)}</h2></div><p class="section-note">{E(note)}</p></div>{body}</section>'
def news(item):
 out=H.news_card(item)
 extra=tags(item.get('educationLevels',[])+item.get('audienceTypes',[])+item.get('scopeTags',[]))
 if item.get('region'):extra+=H.detail('地区',item['region'])
 if item.get('ageRestriction'):extra+=H.detail('来源明示年龄条件',item['ageRestriction'])
 if item.get('eventDate') and item['eventDate']!=item.get('date'):extra+=H.detail('事件日期',item['eventDate'])
 return out.replace('</h3>','</h3>'+extra,1)
def portrait(profile):
 im=profile['portrait'];p=im.get('path');name=profile['name'];image_label='相关官方配图' if im.get('imageKind')=='reference' else '照片'
 if not p:
  if profile['id'].startswith(('p007-', 'p008-', 'p009-', 'p011-', 'p012-', 'p013-')):
   return '<span class="portrait-placeholder" aria-label="'+E(name+'：暂缺头像')+'"><span>暂缺头像</span></span>'
  direct=im.get('imageUrl')
  link=direct if direct and direct.startswith('https://') else im['sourcePage']
  label='查看原始肖像' if direct else '查看人物资料'
  return '<a class="portrait-placeholder" href="'+E(link)+'" target="_blank" rel="noopener noreferrer" aria-label="'+E(name+'：'+label)+'"><span>'+E(label)+' ↗</span></a>'
 path=(H.ROOT/p).resolve()
 assert path.is_relative_to(H.ROOT.resolve()) and path.is_file(),('Invalid portrait path',p)
 import base64,mimetypes
 uri='data:'+(mimetypes.guess_type(path)[0] or 'image/jpeg')+';base64,'+base64.b64encode(path.read_bytes()).decode()
 return f'<a class="portrait-link" href="{E(im["sourcePage"])}" target="_blank" rel="noopener noreferrer" aria-label="{E(name)}的{image_label}来源"><img class="portrait{" portrait-reference" if im.get("imageKind")=="reference" else ""}" src="{uri}" alt="{E(im["alt"])}" loading="lazy" decoding="async" width="88" height="104"></a>'

def person(item,profile,evidence_updates=()):
 item=dict(item)
 applied=[u for u in evidence_updates if u["itemId"]==item["id"]]
 for update in applied:item.update(update["after"])
 related=''.join('<p><a href="'+E(v['url'])+'">'+E(v['label'])+'</a></p>' for v in item.get('relatedLinks',[]))
 name=H.v(item,'name','person');date=H.v(item,'date','publishedAt','originalDate',default='日期未确认')
 ss=item.get('sources',[])
 if not ss and item.get('source_url'):ss=[{'label':'人物原始发言 / 官方发布','url':item['source_url']}]
 q=dict(item,sources=ss)
 platform=H.v(item,'platform',default='公开一手来源')
 contributions=''.join(f'<li><strong class="contribution-title">{E(c.get("title","代表成果"))}</strong><p>{E(c["text"])}</p>{H.sources({"sources":c.get("sources") or [c["source"]]})}<p class="contribution-boundary">{E(c.get("evidenceNote",""))}</p></li>' for c in profile['contributions'])
 bio=''.join(f'<span>{E(sentence)}</span>' for sentence in profile['bio'])
 profile_limits=''.join(f'<p class="profile-limit"><strong>资料边界：</strong>{E(note)}</p>' for note in profile.get('profileCaveats',[]))
 evidence_update_note=''.join(f'<p class="evidence-update-note">资料补核 {E(u["date"])}：任职与核验边界已用独立官方资料补充；原活动报道及原期快照保留。详见本卡人物资料来源。</p>' for u in applied)
 im=profile['portrait']
 if item.get('first_seen_issue')=='001':evidence_update_note+='<p><a href="#issue=001&amp;page=people&amp;focus=person-dan-fitzpatrick">首次收录：第001期人物原文</a></p>'
 if im.get('path'):
  photo_credit=f'<p class="portrait-credit">{"相关官方配图（非人物肖像）" if im.get("imageKind")=="reference" else "照片"}：{E(im["credit"])} · <a href="{E(im["sourcePage"])}" target="_blank" rel="noopener noreferrer">来源</a></p>'
 else:
  photo_credit=f'<p class="portrait-credit">肖像来源说明：{E(im.get("missingReason") or im.get("evidenceNote") or "尚未取得可可靠核对身份的官方公开肖像，保留文字占位。")}</p>'
 image_kind_note='<p class="portrait-kind">相关官方配图，非人物肖像。</p>' if im.get('imageKind')=='reference' else ''
 profile_body=f'''<div class="person-profile" data-profile-id="{E(profile['id'])}"><div class="profile-heading">{portrait(profile)}<div><p class="profile-kicker">人物背景</p><h3 class="person-name">{E(name)}</h3><p class="person-identity">{E(profile['identity'])}</p>{image_kind_note}</div></div><p class="person-bio">{bio}</p><p class="follow-reason"><strong>持续关注 · 编辑判断</strong>{E(profile['followReason'])}</p><details class="profile-details"><summary>代表成果与资料来源</summary><ol class="contribution-list">{contributions}</ol><p class="profile-source-label">简介与身份依据</p>{H.sources({'sources':profile['profileSources']})}{profile_limits}{photo_credit}<p class="portrait-rights">{E(im['rightsStatus'])}</p></details><p class="profile-updated">人物资料更新：<time datetime="{E(profile['profileUpdatedAt'])}">{E(profile['profileUpdatedAt'])}</time></p></div>'''
 return f'''<article class="x-card person-card" id="{E(item['id'])}" tabindex="-1">{profile_body}<div class="person-update"><div class="card-top"><span class="pill">本期动态</span><span>原文日期：{E(date)}</span></div><p class="role">{E(H.v(item,'role'))} · {E(platform)}</p><h4>{E(H.v(item,'title','headline'))}</h4><p>{E(H.v(item,'summary','what'))}</p>{H.detail('值得留意',H.v(item,'why','significance','analysis'))}{H.detail('事实与观点',H.v(item,'fact_vs_opinion','factOpinionBoundary'))}{H.detail('边界与限制',H.v(item,'caveat','limits','limitation'))}{H.detail('事件日期',H.v(item,'event_date') if item.get('event_date') and item['event_date']!=date else '')}<p class="all-source-label">{E(H.v(item,'freshness','timeLabel'))} · {E(H.v(item,'verification','evidenceLevel'))}</p>{H.sources(q)}{related}{evidence_update_note}</div></article>'''

def classroom_plan(plan):
 if not plan:return ''
 bullets=lambda values:'<ul>'+''.join('<li>'+E(v)+'</li>' for v in values)+'</ul>'
 steps='<ol>'+''.join('<li><strong>'+E(x['minutes'])+'分钟</strong> '+E(x['activity'])+'</li>' for x in plan['steps'])+'</ol>'
 assess='<ul>'+''.join('<li><strong>'+E(x['dimension'])+'</strong>：'+E(x['observable'])+'</li>' for x in plan['assessment'])+'</ul>'
 return '<details class="classroom-plan"><summary>本期精选 · 可备课活动方案</summary><h4>'+E(plan['title'])+'</h4>'+H.detail('适用与时长',plan['stage']+'；'+plan['duration'])+H.detail('方案状态',plan['status'])+'<h5>目标</h5>'+bullets(plan['goal'])+'<h5>材料</h5>'+bullets(plan['materials'])+H.detail('教师参考提示词',plan['prompt'])+'<h5>课堂流程</h5>'+steps+'<h5>观察量规</h5>'+assess+H.detail('预期作品',plan['expectedOutput'])+H.detail('安全边界',plan['safety'])+H.detail('家庭延伸',plan['homeExtension'])+H.detail('证据边界',plan['evidenceBoundary'])+'</details>'

def creative(item,i):
 body=H.creative_card(item,i)
 if item.get('evidenceType'):
  body=body.replace('</h3>','</h3><p class="criteria-note"><strong>证据类型：</strong>'+E(item['evidenceType'])+'</p>',1)
 body=body.replace(f'id="{E(item["id"])}"',f'id="idea-{E(item["id"])}" data-idea-id="{E(item["id"])}" tabindex="-1"',1)
 old=f'<span class="pill neutral">{E(H.v(item,"category",default="灵感库"))}</span>'
 body=body.replace(old,'',1)
 body=body.replace('</h3>','</h3>'+tags(item['categories'])+tags(item['educationLevels']+item['audienceTypes']+item.get('scopeTags',[])),1)
 body=body.replace('<details>',f'<p class="uses"><strong>用途</strong> · {E("；".join(item["uses"]))}<br><strong>难度</strong> · {E(item.get("difficulty","未标注"))}</p><p class="catalog-meta">加入时间：{E(item["firstSeen"])} · 首次收录：第 {E(item["firstIssue"])} 期<br>原始日期：{E(item["originalDate"])}<br>资料更新：{E(item["updatedAt"])} · 最新核验：{E(item.get("lastVerified","未标注"))}</p><details>',1)
 body=body.replace('<p class="freshness">','<p class="freshness">收录当期标记：',1)
 related='、'.join(item.get('relatedIssues',[item['firstIssue']]))
 body=body.replace('<details>', '<p class="catalog-meta">关联期数：'+E(related)+' · '+E(item.get('reproductionStatus','编辑整理，未实测'))+'</p><details>',1)
 body=body.replace('<summary>复现思路与教育迁移</summary>','<summary>复现思路、教育迁移与使用边界</summary><p>'+E(item['stageBasis'])+'</p>',1)
 if item.get('classroomPlan'):body=body.replace('</article>',classroom_plan(item['classroomPlan'])+'</article>')
 return body

def distribution(items):
 """One count per article: multiple stages and cross-stage labels go in one bucket."""
 columns=['学前教育','小学教育','初中教育','高中阶段教育','高等教育','跨学段','未限定']
 rows={}
 for item in items:
  topic=item.get('category') or '未分类'
  stages=list(dict.fromkeys(item.get('educationLevels',[])))
  bucket='跨学段' if '跨学段' in item.get('scopeTags',[]) or len(stages)>1 else stages[0] if stages else '未限定'
  rows.setdefault(topic,{c:[] for c in columns})[bucket].append(item['id'])
 return columns,rows

def distribution_table(issue):
 items=issue['education']['items'];columns,rows=distribution(items)
 peak=max(len(ids) for row in rows.values() for ids in row.values())
 head='<tr><th scope="col">主题 / 学段</th>'+''.join(f'<th scope="col">{E(c)}</th>' for c in columns)+'<th scope="col">合计</th></tr>'
 body=''
 for topic,row in rows.items():
  body+=f'<tr><th scope="row">{E(topic)}</th>'
  for col in columns:
   ids=row[col];n=len(ids);shade=round(n/peak*4) if n else 0
   content=(f'<a href="#issue={E(issue["id"])}&amp;page=education&amp;focus={E(ids[0])}" data-page="education" data-focus="{E(ids[0])}" aria-label="{E(topic)}，{E(col)}，{n} 条，查看教育前沿">{n}</a>' if n else '<span>0</span>')
   body+=f'<td class="heat heat-{shade}" data-topic="{E(topic)}" data-stage="{E(col)}" data-count="{n}">{content}</td>'
  body+=f'<td class="row-total">{sum(map(len,row.values()))}</td></tr>'
 totals=[sum(len(row[c]) for row in rows.values()) for c in columns]
 foot='<tr><th scope="row">本期条目</th>'+''.join(f'<td>{n}</td>' for n in totals)+f'<td>{len(items)}</td></tr>'
 table=f'<div class="matrix-scroll" role="region" aria-label="本期关注分布表，可横向滚动" tabindex="0"><table class="attention-table"><caption class="sr-only">第 {E(issue["id"])} 期教育收录：按原有主题标签与单一学段桶统计，共 {len(items)} 条。</caption><thead>{head}</thead><tbody>{body}</tbody><tfoot>{foot}</tfoot></table></div>'
 return section('THIS ISSUE / COVERAGE','本期关注分布表',table+f'<p class="matrix-key"><span class="heat heat-0">0</span><span class="heat heat-2">少</span><span class="heat heat-4">多</span> 色深仅表示本期收录数量；点击非零数字可查看对应教育条目。</p><p class="criteria-note">统计本期 {len(items)} 条有来源的教育内容，含明确标注的背景资料。主题沿用条目分类；每条只计一次。多学段标签或“跨学段”统一计入跨学段列，不向各学段重复展开；无明确学段计入未限定。职业教育、成人与继续教育、教育工作者仍在条目中独立标注。</p><p class="criteria-note">这是本期选题分布，不代表全网热度或教育成效。当前只展示本期数量，不生成趋势与涨幅；0 表示本期未收录。</p>','主题 × 学段 · 数量由本期内容自动计算','distribution')

def experiments_section(issue,editorial):
 items={x['id']:x for x in issue['education']['items']};cards=''
 for n,item in enumerate(editorial['experiments'],1):
  refs=''.join(f'<a href="#issue={E(issue["id"])}&amp;page=education&amp;focus={E(ref)}" data-page="education" data-focus="{E(ref)}">依据：{E(items[ref]["title"])}</a>' for ref in item['sourceIds'])
  cards+=f'''<article class="experiment-card" id="{E(item['id'])}"><span class="experiment-number">0{n}</span><h3>{E(item['title'])}</h3><p class="experiment-meta"><strong>适用对象</strong>{E(item['audience'])}<br><strong>预计投入</strong>{E(item['estimatedMinutes'])}</p><p>{E(item['steps'])}</p><p class="verification-goal"><strong>验证目标</strong>{E(item['verificationGoal'])}</p><p class="experiment-status">{E(item['status'])}</p><div class="sources">{refs}</div></article>'''
 return section('THIS WEEK / SMALL TESTS','本周值得试的 3 件事','<div class="experiment-grid">'+cards+'</div><p class="criteria-note">以下为基于本期来源的编辑建议；时间为估计，未实测，也不会自动执行。仅使用已有授权的工具及公开、自编或获准材料，不上传学生个人信息；试验记录不等于学习成效证据。</p>','从一个小问题开始，先定验证目标，再决定是否继续。','experiments')

def changes_section(issue,editorial):
 changes=editorial['changes']
 if not changes['items']:
  headline="首期建立基线" if changes["status"]=="baseline" else "本期未核验到新增变化"
  body=f'''<div class="changes-baseline" data-changes-status="{E(changes['status'])}"><p><strong>{E(headline)}</strong></p><p>{E(changes['note'].replace('首期建立基线。','',1))}</p><a href="#issue={E(changes['baselineIssue'])}&amp;page=education">首次收录基线：第 {E(changes['baselineIssue'])} 期 · {E(changes['baselineDate'])}</a></div>'''
 else:
  body='<div class="change-list">'
  for c in changes['items']:
   body+=f'''<article class="change-card"><h3>{E(c['title'])}</h3><p><strong>上次</strong> · {E(c['previous'])}</p><p><strong>现在</strong> · {E(c['current'])}</p><p class="criteria-note">原文日期：{E(c['sourceDate'])} · 变化类型：{E(c['changeType'])}</p>{H.sources({'sources':c['sources']})}<p><a href="#issue={E(c['firstIssue'])}&amp;page=education&amp;focus={E(c['firstItemId'])}">首次收录：第 {E(c['firstIssue'])} 期</a> · <a href="#issue={E(c['previousIssue'])}&amp;page=education&amp;focus={E(c['previousItemId'])}">对照：第 {E(c['previousIssue'])} 期</a></p></article>'''
  body+='</div>'
 return section('SINCE LAST ISSUE','相比上次变了什么',body,'只记录有原文依据的变化，区分来源日期与收录日期。','changes')

def editorial_record(issue,editorial):
 logs=''.join(f'<li><strong>{E(log["date"])} · {E(log["version"])} · {E(log["type"])}</strong><span>{E(log["summary"])}</span></li>' for log in editorial['revisionLog'])
 corrections=editorial.get('factCorrections',[])
 correction_html='<p class="no-corrections">尚无事实更正记录。上面的版本修订不等于事实纠错；如后续发现错误，将保留原内容、更正内容、日期、原因及依据。</p>' if not corrections else '<ol>'+''.join(f'<li><strong>{E(c["date"])} · {E(c["itemId"])}</strong><p>原记录：{E(c["before"])}<br>更正：{E(c["after"])}<br>原因：{E(c["reason"])}</p>{H.sources({"sources":c["sources"]})}</li>' for c in corrections)+'</ol>'
 updates_html=''.join(f'<li><strong>{E(u["date"])} · {E(u["kind"])} · {E(u.get("name",u["itemId"]))}</strong><p>{E(u["reason"])}</p><p>原记录：{E(u["before"]["role"])}<br>补核后：{E(u["after"]["role"])}</p>{H.sources({"sources":u["sources"]})}</li>' for u in editorial.get('evidenceUpdates',[]))
 if updates_html:updates_html='<h3>证据补充</h3><ul class="evidence-updates">'+updates_html+'</ul>'
 body=f'''<div class="method"><div><h3>证据怎样区分</h3><ul class="evidence-types"><li><strong>官方公告</strong>可确认公布了什么；可用性、价格、交割或学习效果仍要看具体条件。</li><li><strong>研究结果</strong>保留样本、设计与限制；自报感受、相关性和前后差异不自动构成因果证据。</li><li><strong>人物观点与教师自述</strong>说明是谁的观察，不把个人经验写成普遍结论。简介与动态分别标日期。</li><li><strong>编辑建议 · 未实测</strong>包括本期三个尝试和创意迁移，提供待验证方向，不宣称已复现或有效。</li></ul><p>原始日期、事件日期、首次收录、资料更新与核验时间各自保留；历史条目不包装成本周新发布。</p><p>创意条目优先配原作示例、官网图片或页面截图，并标注图片类型和来源；官网参考图不当作学员作品或教学成效。除单独注明的许可外，公开转载许可未确认；来源公开和署名不表示作者授权或背书。</p></div><div><h3>版本修订日志</h3><p>采集截止：{E(issue.get("cutoff",issue["date"]))}。期刊快照：第 {E(issue["id"])} 期，{E(issue["date"])}。人物资料另标核验日期。</p><ol class="revision-log">{logs}</ol>{updates_html}<h3>事实更正</h3>{correction_html}</div></div>'''
 return section('EDITORIAL RECORD','本期来源与修订',body,'版本增补、版式调整与事实更正分别记录。','method')

def business_supplement(issue,root):
 path=root/'data'/('business-'+issue['id']+'.json')
 if not path.is_file():return ''
 items=json.loads(path.read_text())
 cards=''
 for item in items:
  cards+=f'<article class="summary-card"><p class="section-kicker">{E(item["kind"])}</p><h3>{E(item["title"])}</h3>{H.detail("谁会付钱",item["customer"])}{H.detail("怎么收费、怎么交付",item["mechanism"])}{H.detail("证据与口径",item["evidence"])}{H.detail("成本与限制",item["cost"])}{H.sources(item)}</article>'
 trial="""<article class="summary-card supplement-trial"><p class="section-kicker">独立开发与接单 · 待验证，不是市场报价</p><h3>要较快验证回款，先卖一份交付，不先做订阅平台</h3><p><strong>首选：小活动内容包。</strong>用虚构素材做一个样张：同一主题的手机互动页＋一张海报＋一份可编辑活动文案。先找已有活动日程的小机构、独立教研团队或社群运营者。假设试报价 ¥399／套，约定两天内交付、一轮修改。直接成本上限 ¥50、工时上限 3 小时；报价用于验证，非市场均价。先用现有工具，不为样单买订阅或投广告。</p><p><strong>7 天验证：</strong>联系 5 位已认识、愿意聊的潜在买家，问最近一次做类似交付花多久、有无下次使用日期；只把愿意按明确范围付款算作有效信号。0 单就换人群或交付件，不先开发。做过 2 单后，若同一客户愿订下下一次活动，再试按月包。</p><p><strong>两个可比较的方向：</strong>有稳定内容来源的团队可试「一段原始录音→三条短片＋一段简介」，先确认素材授权；已有固定文档再试「定期材料→可编辑模板与填报清单」。服务短期可能更快收款，但需要主动获客；真正的复购，要用下一笔付款验证。</p></article>"""
 if issue['id']=='013':
  trial='<article class="summary-card supplement-trial"><p class="section-kicker">首单验证 · 未验证，不是市场报价</p><h3>让一位陌生教师独立开课，比再造一个工具更有价值</h3><p>选现有候鸟绘本中的一次小活动，用成人虚构样张。付费范围拟为一张可编辑双面 A4（儿童任务页／教师时间安排、一句口头提醒、离线备用），一次场地文字替换、一次合并修改。儿童自有作品保留，不收费扣留。</p><p>验收：未参与制作的带课老师能打印后独立走完开场和分享，不求助作者。先确认真实场次、数量、验收人、固定费用与付款日，再定制；周末最多2小时准备一份样张。7天无人愿为具体交付付款，先缩小或换对象，不做平台或买订阅。咨询、报价、实收、复购分别记。</p></article>'
  return section('BUSINESS CASE NOTES','AI 创业与创收案例','<div class="three-grid">'+cards+'</div>'+trial,'5 个不同市场的订阅、数字产品、采购、作者自报及平台规则对照；顾客与利润均需单独验证。','business-cases')
 if issue['id']=='012':
  trial='<article class="summary-card supplement-trial"><p class="section-kicker">本周首单验证 · 编辑假设</p><h3>一个现成互动课，卖一页验收而非平台</h3><p>给已有模块、明确上线日的教研或课程团队看样张。测一模块、两种浏览器或设备，一页按优先级列问题，含一次修后复测。旧作品可以证明排查方法，但未实测不编缺陷。开始前明确谁验收、回款日、测试资料范围和报价。周末仅花 2 小时备一个样张，七天若没人愿为明确范围付款，先缩交付或换对象，不做平台。咨询、报价、实际到账和复购分开记。</p><p><a href="https://www.upwork.com/freelance-jobs/apply/Hiring-Learning-Digital-Learning-Specialists-Multiple-Positions_~022132428954529094965/">需求出处</a>：线上课程第 4 项为 QA；整帖 US$15–40/小时不是 QA 实付率，岗位不保证仍招。</p></article>'
  return section('BUSINESS CASE NOTES','AI 创业与创收案例','<div class="three-grid">'+cards+'</div>'+trial,'4 个对照：联网支付数据、展商自报和未验证定制方案分开。','business-cases')
 if issue['id']=='011':
  trial='<article class="summary-card supplement-trial"><p class="section-kicker">本周付费验证 · 未验证，不是报价</p><h3>给已有日期的活动，试交一套能直接印的候鸟物料</h3><p>一张自有素材活动卡、一页可印文件、一份可编辑源稿，且只含一轮合并修改。不造生成平台、不投流、不买新订阅。先用现有样张，看主办方能否确认具体场次、付费预算、验收人和付款日。明确授权后才接触实际买家。</p><p>周末上限 3 小时。7 天内若没人愿意为明确交付付费，改对象或缩交付，不继续开发；第二次真实付款才算复购信号。分别记沟通、制件、返工、成本和到账。</p></article>'
  return section('BUSINESS CASE NOTES','AI 创业与创收案例','<div class="three-grid">'+cards+'</div>'+trial,'4 个小产品，含已停止销售新积分的反例。标价、收入口径、利润与到账分开。','business-cases')
 if issue['id']=='010':
  trial='<article class="summary-card supplement-trial"><p class="section-kicker">本周首单验证 · ¥399 仅是假设</p><h3>让主办方自己改一次模拟活动日期</h3><p>沿用他们现有的报名渠道，在他们自己的账号做一次模拟。让负责人用微信复扫原印码，对齐活动页、可编辑海报和群发文案；登记谁能改页面、谁验收、链接到哪天。只卖他们确实耗时的那部分，不做新报名后台。约定一轮修改、交付文件、付款日期。七天内找五位实际办活动的人，若无人愿为具体场次付款就改内容或对象，不继续开发。成本、工时、返工、实收分开记。</p></article>'
  return section('BUSINESS CASE NOTES','AI 创业与创收案例','<div class="three-grid">'+cards+'</div>'+trial,'4 个中国与海外案例；收入口径、标价、团队自报和利润分开。','business-cases')
 if issue['id']=='009':
  trial="""<article class="summary-card supplement-trial"><p class="section-kicker">¥399 只是试报价 · 编辑假设</p><h3>先做一场交付，再考虑每月收费</h3><p>同一个候鸟作品当样张。用虚构活动改一次日期与地点，扫描同一二维码，检查手机页、可编辑海报和新版分享文案一致，主办方原有报名链接不变。旧图不会自动更新。首次人工同步，不搭新报名系统。</p><p>找已有活动频率且能说清谁付款的主办方，先问上次改期是哪份材料最难改。只试一场、一轮合并修改，约定验收人和验收后付款时限。直接成本暂以 ¥50、总工时以 3 小时为上限；记录沟通、制作、返工、工具费和真实到账。</p><p>如果 7 天内没有一个人愿意为这个范围付费，先调整对象或删掉不需要的交付物，别接着开发。只有同一客户再付款，或第二个买家买同一种组合，才考虑模板和月包。点赞、咨询、试价、收到钱是四件事。</p></article>"""
  return section('BUSINESS CASE NOTES','AI 创业与创收案例','<div class="three-grid">'+cards+'</div>'+trial,'五个国内外小产品或团队案例（含一个计费结构对照），不把历史数据、预期和利润混算。','business-cases')
 return section('BUSINESS CASE NOTES','AI 创业与创收案例','<div class="three-grid">'+cards+'</div>'+trial,'5 个国内外案例，外加 1 条本地采购线索。历史营收、公开定价与未验证方案分开。','business-cases')


def vibe_pick(current='008'):
 if current=='013':
  return '<div class="summary-card supplement-trial"><p class="section-kicker">本周个人作品候选 · 原创方案，未制作</p><h3>黑布林配色：三次猜出一张颜色明信片</h3><p>机制参考 Color Match Game，使用三个自画圆形果子（李子、青梨、橙子），只留色相、饱和度、明度三个滑条和三次提交。首次不显示分数，第二次只提示一个参数。用 Work/Codex＋Canvas 或 CSS，免登录、无后台，约 2–3 小时，中等。手机普通浏览器和微信内核对滑杆不误滚、提示可读、重试与保存；15–20秒先拍猜测、再拍揭晓和原创明信片。原作素材或代码不复制。接单验证：是否有实际活动方提供确切主题、日期、验收人并为可替换主题的小游戏付费；没有就停止，不先造订阅。</p><p><a href="https://colormatchgame.net/zh/">机制参考原作品</a></p></div>'
 if current=='012':
  return '<div class="summary-card supplement-trial"><p class="section-kicker">本周可动手 · 尚未制作</p><h3>留一笔给下一只：让一次帮助变成下一关</h3><p>用 Work/Codex 和 Canvas 做一屏：在两点间画一笔，让下一只候鸟接着上一笔过桥。只留画、撤销、下一轮，不加账号、AI 接口或地图；约 2–3 小时，中等。手机普通浏览器和微信内检查拖画不滚屏、旧线可辨、撤销仅作用于当前笔。15–20 秒先拍当前画法，再拍下一关继承上一笔。接单信号不是点赞，是主办方能提出真实活动日、验收人，并愿为可替换主题的一屏交付付费。<a href="https://light4gamer.itch.io/firework-letters">机制参考：Firework Letters</a>。</p></div>'
 if current=='011':
  return '<div class="summary-card supplement-trial"><p class="section-kicker">本周可动手 · 尚未制作</p><h3>候鸟剪影：拖一片翅膀，孩子讲出为什么</h3><p>用现成原创绘本一页，做一个轻量网页：三块原创剪影拖进一处候鸟歇脚地；松手只显示两种结果「适合／想再试」。不接 AI 接口，不加登录和地图。约 2–3 小时；手机普通浏览器和微信内分别检查手势、回退与字号。15 秒展示从第一次拖动到揭晓，再让对方说哪一处帮了小鸟。接单信号是组织者提供真实场次并愿为可换主题的同款交付付款；非已验证需求。</p></div>'
 if current=='010':
  return '<div class="summary-card supplement-trial"><p class="section-kicker">本周可动手 · 尚未制作</p><h3>歇脚点：让真实记录和故事设想一眼分清</h3><p>一屏放现有原创候鸟示意图，改两点标签：有记录的地点／故事设想的歇脚点。可点一处读解释；不做登录、地图服务或新素材。预计 1–2 小时。手机微信和普通浏览器分别检查扫码、点击和文字清晰。录 15 秒对比两版，找两位首次体验者指出有记录的位置；接单信号是主办方愿意带着具体活动日期，确认验收并为可替换主题的交付付款。不展示敏感鸟类位置。</p></div>'
 if current=='009':
  return '''<div class="summary-card supplement-trial"><p class="section-kicker">本期动手精选 · 方案，未开发</p><h3>给候鸟画一条回家路</h3><p>黑脸琵鹭 E02 两个有记录的点：2010 年韩国仁川环志放飞、2026 年 11 月深圳湾拍到。三选一只提供想象停靠点，点一下得到原创卡片。页面和 PNG 同时标清：实心点＝有观测记录；空心点＝你选的想象停靠点；虚线＝想象路线，不是追踪记录。</p><p><strong>一晚原型，约 2–3 小时：</strong>一屏、三张静态 PNG、点选并保存；用 Work/Codex＋HTML，不接地图、后台或登录。实际手机测试从扫码开始，选点并保存，关闭后再找回成品，问首次体验者哪些点是真实的。鸿蒙与微信内保存另测，截图仅为后备。</p><p><strong>15 秒录屏：</strong>成品先出现，然后真实点选、揭晓、展示保存后的卡片。验证接单可沿用同一作品，给活动主办方看，详见行业动态的试单清单。<a href="https://www.forestry.gov.cn/c/www/dzbhdt/696957.jhtml">黑脸琵鹭 E02 原始记录 →</a></p></div>'''
 return """<div class="summary-card supplement-trial"><p class="section-kicker">本期动手精选 · 编辑方案，未实做</p><h3>给候鸟画一条回家路</h3><p>点三个原创示意停歇点，彩线依次连起来，存成一张手机明信片。</p><ul><li><strong>只做：</strong>三个点、撤销重来、保存 PNG。用 Work/Codex ＋ Canvas，不做 3D、地图 API、联机或账号。路线为虚构示意，不是候鸟数据。</li><li><strong>投入：</strong>先用 2–3 小时做原型，估计值；发布前用手机测点按、撤销、保存和图片文字大小。</li><li><strong>拍 15 秒：</strong>前 3 秒空白地图，中间点三站，最后展示保存后的明信片。先看有没有人玩完，或主动问能否换成自己的路线、主题、任务。</li></ul></div>"""

def snapshot(issue,requirements,profiles,editorial,root=ROOT):
 education=issue['education'];people=issue.get('publicFigures',[])
 sums=''
 for i,s in enumerate(education.get('summaries',[])[:5],1):
  if isinstance(s,str):s={'title':f'本期观察 {i}','summary':s}
  target=s.get('target') or (education['items'][i-1]['id'] if len(education['items'])>=i else 'education')
  page=s.get("page","education")
  sums+=f'<article class="summary-card"><span class="summary-number">{i:02d}</span><h3>{E(H.v(s,"title","headline"))}</h3><p>{E(H.v(s,"summary","body","text"))}</p><a href="#issue={E(issue["id"])}&amp;page={E(page)}&amp;focus={E(target.lstrip("#"))}" data-page="{E(page)}" data-focus="{E(target.lstrip("#"))}">阅读全文 →</a></article>'
 preview=f'<section class="summary-section" id="digest"><div class="section-head"><div><p class="section-kicker">THE SHORT READ / 第 {E(issue["id"])} 期</p><h2>本期重点速览</h2></div><p class="section-note">{E(issue["date"])} · {len(education["items"])} 条教育观察 · {len(people)} 位公众人物</p></div><div class="three-grid">{sums}</div><p class="scope-note">观察窗口 {E(issue["window"]["start"])} 至 {E(issue["window"]["end"])}。窗口外的资料标为背景；收录时间不等于原作发布时间。</p></section>'+distribution_table(issue)+experiments_section(issue,editorial)+changes_section(issue,editorial)
 if issue['id']=='013':
  preview='<section class="summary-card supplement-trial"><p class="section-kicker">第 013 期 · 公开版</p><h2>12 个 Vibe Coding 候选成品，10 个常规创意</h2><p>创意新增22条，累计218条。常规案例是已完成的历史灵感补收，不计作当周首发；原作入口见各条，配图为原创机制图卡，非截图；未独立试玩及移动端验收，人物缺真实头像明确标注。</p><div class="sources"><a href="#issue=013&amp;page=preview&amp;view=library&amp;scope=issue&amp;categories=Vibe%20Coding%20%E5%B0%8F%E4%BD%9C%E5%93%81" data-library-deep-link>本期 Vibe Coding ↗</a><a href="#issue=013&amp;page=industry&amp;focus=business-cases" data-page="industry" data-focus="business-cases">AI 创业与创收 ↗</a></div></section>'+preview
 if issue['id']=='012':
  preview='<section class="summary-card supplement-trial"><p class="section-kicker">第 012 期 · 公开版</p><h2>10 个 Vibe Coding 作品，10 个常规创意</h2><p>原作或演示见各条来源；本刊图卡不是截图。未独立试玩，不冒充原作素材；缺失真头像逐条明示。</p><div class="sources"><a href="#issue=012&amp;page=preview&amp;view=library&amp;scope=issue&amp;categories=Vibe%20Coding%20%E5%B0%8F%E4%BD%9C%E5%93%81" data-library-deep-link>本期 Vibe Coding ↗</a><a href="#issue=012&amp;page=industry&amp;focus=business-cases" data-page="industry" data-focus="business-cases">AI 创业与创收 ↗</a></div></section>'+preview
 if issue['id']=='011':
  preview='<section class="summary-card supplement-trial"><p class="section-kicker">第 011 期 · 公开版</p><h2>10 个 Vibe Coding 小作品，10 个常规创意</h2><p>成品与制作方式均有可回溯来源；本期尚未独立完成试玩或手机验证。人物暂缺可嵌入真头像。</p><div class="sources"><a href="#issue=011&amp;page=preview&amp;view=library&amp;scope=issue&amp;categories=Vibe%20Coding%20%E5%B0%8F%E4%BD%9C%E5%93%81">本期 10 个 Vibe Coding 小作品 ↗</a><a href="#issue=011&amp;page=industry&amp;focus=business-cases" data-page="industry" data-focus="business-cases">AI 创业与创收案例 ↗</a></div></section>'+preview
 elif issue['id']=='010':
  preview='<section class="summary-card supplement-trial"><p class="section-kicker">第 010 期 · 公开版</p><h2>10 个 Vibe Coding 小作品，10 个常规创意</h2><div class="sources"><a href="#issue=010&amp;page=preview&amp;view=library&amp;scope=issue&amp;categories=Vibe%20Coding%20%E5%B0%8F%E4%BD%9C%E5%93%81">本期 10 个 Vibe Coding 小作品 ↗</a><a href="#issue=010&amp;page=industry&amp;focus=business-cases" data-page="industry" data-focus="business-cases">AI 创业与创收案例 ↗</a></div></section>'+preview
 elif issue['id']=='009':
  preview='<section class="summary-card supplement-trial" aria-label="第009期新内容"><p class="section-kicker">第 009 期 · 公开版</p><h2>20 个新案例，1 个动手项目</h2><div class="sources"><a href="#issue=009&amp;page=preview&amp;view=library&amp;scope=issue&amp;categories=Vibe%20Coding%20%E5%B0%8F%E4%BD%9C%E5%93%81">本期 10 个 Vibe Coding 小作品 ↗</a><a href="#issue=009&amp;page=industry&amp;focus=business-cases" data-page="industry" data-focus="business-cases">AI 创业与创收案例 ↗</a></div></section>'+preview
 elif issue['id']=='008' and (root/'data'/('business-'+issue['id']+'.json')).is_file():
  preview=('<section class="summary-card supplement-trial" aria-label="补充内容入口"><p class="section-kicker">11 月 25 日 · 第 008 期公开增补</p><h2>新增 10 个 Vibe Coding 作品与创收专题</h2><div class="sources"><a href="#issue=008&amp;page=preview&amp;view=library&amp;categories=Vibe%20Coding%20%E5%B0%8F%E4%BD%9C%E5%93%81">Vibe Coding 小作品 ↗</a><a href="#issue=008&amp;page=industry&amp;focus=business-cases" data-page="industry" data-focus="business-cases">AI 创业与创收案例 ↗</a></div></section>')+preview
 frontier=render_frontier(issue)
 figures=section('PEOPLE & SIGNALS','公众人物言论','<div class="x-grid">'+''.join(person(x,profiles[x['id']],editorial.get('evidenceUpdates',[])) for x in people)+'</div>',f'{len(people)} 位人物的背景、代表成果与具体公开动态。人物资料与本期动态分别标注日期；代表成果可展开查看，不把简介计作动态，不作无证据热度排名。','people')
 notes=section('HOW THIS WEEKLY WORKS','更新须知',requirements+('<p class="scope-note">Vibe Coding 小作品每期至少 10 个，和常规创意分别收录；AI 创业与创收覆盖国内外，不限行业，优先独立开发、个人或小团队。历史经营披露和待验证方案分开。</p>' if issue['id'] in ['008','009','010','011','012','013'] else ''),'内容范围、保存方式与每周更新标准','updates')
 notes+=editorial_record(issue,editorial)
 return ''.join(f'<div class="weekly-page" id="page-{key}" data-weekly-page="{key}"'+('' if key=='preview' else ' hidden')+f'>{body}</div>' for key,body in [('preview',preview),('education',frontier),('people',figures),('shenzhen',render_shenzhen(issue,root)),('industry',business_supplement(issue,root)+render_industry(issue,root)),('updates',notes)])

def render_frontier(issue):
 items=issue['education']['items']
 if issue['id']=='001':
  body='<div class="news-grid">'+''.join(news(x) for x in items)+'</div>'
 else:
  groups=[('技术与研究','模型能力、学习科学与教育技术；保留具体研究及适用范围。'),('教学实践','课程、教师发展与教学应用；活动日程不等于完成或成效。'),('政策与评价','治理、安全、评价与政策；区分正式规则、倡议和研究评估。')]
  body='<nav class="education-group-nav" aria-label="教育前沿分类">'+''.join('<a href="#issue='+E(issue['id'])+'&amp;page=education&amp;focus=education-group-'+str(i)+'">'+E(name)+'</a>' for i,(name,_) in enumerate(groups))+'</nav>'
  for i,(name,note) in enumerate(groups):
   subset=[x for x in items if x['frontierCategory']==name]
   body+='<section class="education-group" id="education-group-'+str(i)+'" tabindex="-1"><h3>'+E(name)+' <span class="pill neutral">'+str(len(subset))+' 条</span></h3><p class="criteria-note">'+E(note)+'</p><div class="news-grid">'+''.join(news(x) for x in subset)+'</div></section>'
 return section('EDUCATION FRONTIER','AI 教育前沿',body,'技术与研究、教学实践、政策与评价。企业产品的商业模式与财务另见行业动态。','education')

def facet(label,dimension,values):
 return f'<fieldset class="filter-set"><legend>{E(label)} · 可多选</legend><div class="filter-row">'+''.join(f'<button type="button" class="filter facet" data-dimension="{E(dimension)}" data-value="{E(x)}" aria-pressed="false">{E(x)}</button>' for x in values)+'</div></fieldset>'

def build(root=ROOT):
 H.ROOT=root
 manifest=json.loads((root/'data/issues.json').read_text());catalog=json.loads((root/'data/ideas.json').read_text());ideas=catalog['items']
 issues=[json.loads((root/'data'/x['file']).read_text()) for x in manifest['issues']]
 assert len({x['id'] for x in ideas})==len(ideas),'Duplicate creative IDs'
 assert len({x['id'] for x in issues})==len(issues),'Duplicate issue IDs'
 assert manifest['latestIssueId'] in [x['id'] for x in issues]
 for x in issues:
  assert all(i in {j['id'] for j in ideas} for i in x.get('newIdeaIds',[]))
 latest=next(x for x in issues if x['id']==manifest['latestIssueId'])
 requirements=(root/'requirements-fragment.html').read_text()
 profile_data=json.loads((root/'data/people.json').read_text()); profiles={p['id']:p for p in profile_data['items']}
 for supplement in sorted((root/'data').glob('people-*.json')):
  for profile in json.loads(supplement.read_text())['items']:
   if profile['id'] in profiles: raise ValueError('Repeated public profile ID: '+profile['id'])
   profiles[profile['id']]=profile
 editorials=json.loads((root/'data/editorial.json').read_text())['issues']
 for supplement in sorted((root/'data').glob('editorial-*.json')):
  additions=json.loads(supplement.read_text())['issues']
  assert not (editorials.keys() & additions.keys()), ('Duplicate editorial issue', supplement.name)
  editorials.update(additions)
 snapshots={x['id']:snapshot(x,requirements,profiles,editorials[x['id']],root) for x in issues}
 app={'manifest':manifest,'asOf':catalog['asOf'],'ideas':[{k:x.get(k) for k in ['id','title','summary','tools','uses','categories','educationLevels','audienceTypes','scopeTags','firstIssue','difficultyGroup','firstSeen','addedAt']} for x in ideas]}
 app_json=json.dumps(app,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
 issue_options=''.join(f'<option value="{E(x["id"])}"'+(' selected' if x['id']==latest['id'] else '')+f'>第 {E(x["id"])} 期 · {E(x["date"])} · {E(x["title"])}</option>' for x in reversed(manifest['issues']))
 navigation=''.join(f'<a href="#issue={E(latest["id"])}&amp;page={key}" data-page="{key}"'+(' class="active" aria-current="page"' if key=='preview' else '')+f'>{label}</a>' for key,label in [('preview','本期预览'),('education','AI教育前沿'),('shenzhen','深圳专题'),('industry','行业动态'),('people','公众人物言论'),('updates','更新须知')])
 library=f'''<section class="catalog-head" id="creative"><div class="library-return-row"><a class="button" id="return-weekly" href="#issue={E(latest['id'])}&amp;page=preview" data-return-weekly>← 返回第 {E(latest['id'])} 期周报</a><span class="library-badge">独立累计库</span></div><div class="section-head"><div><p class="section-kicker">THE SHARED IDEA CABINET</p><h2>全部创意</h2></div><p class="section-note">{len(ideas)} 个去重案例 / 方案 · {sum(bool(x.get('image',{}).get('localPath')) for x in ideas)} 项对应配图（含编辑图卡、原作与官网参考图）。图像类型见图注；复现与教学迁移均为编辑建议。</p></div><p class="issue-note">资料截至 {E(catalog['asOf'])}。所有期刊共用这一累计库；切换期刊不会缩减全库。离线文件不会自动获取未来更新。</p>{vibe_pick(latest["id"]) if "Vibe Coding 小作品" in catalog["categoryOrder"] else ""}<div class="catalog-controls"><div class="scope-row" role="group" aria-label="收录范围"><button type="button" class="scope-button" data-scope="all" aria-pressed="true">全部累计</button><button type="button" class="scope-button" data-scope="issue" aria-pressed="false" id="current-new-label">第 {E(latest['id'])} 期新增</button></div><p class="criteria-note" id="scope-hint"></p>{facet('玩法分类','categories',catalog['categoryOrder'])}{facet('教育阶段','educationLevels',catalog['educationLevelOrder'])}{facet('类型与对象','audienceTypes',catalog['audienceTypeOrder'])}{facet('适用范围','scopeTags',catalog['scopeTagOrder'])}<div class="search-row"><label for="idea-query">搜索标题、工具或用途<input id="idea-query" type="search" placeholder="例如：故事、音乐、Docker" autocomplete="off"></label><label for="difficulty">难度<select id="difficulty"><option value="all">全部难度</option><option>入门</option><option>进阶</option><option>分层</option></select></label><button type="button" id="reset-filters" class="button">清除全部筛选</button></div><p class="criteria-note">同组多选满足任一标签即可，不同组同时满足。学段是教学迁移建议，不是产品年龄许可；学前案例指教师准备或陪同演示。职业教育、成人与继续教育、教育工作者独立标注。</p></div><div class="catalog-result-row"><button type="button" id="sort-added" class="button" aria-controls="creative-list">加入时间 ↓ 倒序（最新在前）</button><p class="result-count" id="result-count" aria-live="polite">显示 {len(ideas)} / {len(ideas)} 个条目</p></div><p class="sort-note">按本库加入日期排序，不按原作发布日期。同日条目按收录序号排列；历史记录只有日期，不推定具体时刻。日期未知的条目始终放在末尾。</p><div class="creative-grid" id="creative-list">{''.join(creative(x,i) for i,x in enumerate(ideas,1))}</div><p class="empty-filter" id="empty-filter" hidden>暂时没有符合这些条件的案例。试试减少标签，或清除全部筛选；累计创意不会因此删除。</p></section>'''
 html_doc=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="description" content="六页式AI教育周刊与独立累计创意库，保留公开来源与证据边界。"><title>AI 教育与灵感周刊 · 第 {E(latest['id'])} 期</title><style>{(root/'styles.css').read_text()}</style></head><body><a class="skip" href="#main">跳到正文</a><header class="wrap masthead" id="top"><div class="eyebrow"><span>FIELDNOTES / AI & EDUCATION</span><a id="open-library" class="library-shortcut" href="#issue={E(latest['id'])}&amp;page=preview&amp;view=library" data-open-library>全部创意 <span aria-hidden="true">↗</span></a></div><div class="brand"><h1><span>AI 教育</span><span>与灵感周刊</span></h1><span class="mark" aria-hidden="true">f.</span></div><p class="meta"><span id="issue-label">第 {E(latest['id'])} 期 · {E(latest['date'])}</span><span>资料截至 {E(catalog["asOf"])}</span><span class="edition">公开版 · 第 {E(latest["id"])} 期</span></p><div class="issue-toolbar" id="issue-toolbar"><label class="issue-picker" for="issue-select">选择期刊<select id="issue-select">{issue_options}</select></label><div class="issue-buttons"><button id="previous-issue" class="button" disabled>← 上一期</button><button id="next-issue" class="button" disabled>下一期 →</button><button id="latest-issue" class="button" disabled>回到最新一期</button></div></div><p class="sr-only" id="issue-status" aria-live="polite"></p></header><div class="nav-shell" id="weekly-navigation"><nav class="wrap nav" aria-label="周报页面">{navigation}</nav></div><main class="wrap" id="main"><noscript><p class="nojs">请启用浏览器 JavaScript 以使用六个页面、切期与独立创意库。当前显示最新一期预览。</p></noscript><div id="weekly-panel"><div id="issue-content">{snapshots[latest['id']]}</div></div><div id="library-panel" hidden>{library}</div></main><footer class="wrap footer"><div class="footer-inner"><p>AI 教育与灵感周刊 / <span id="footer-issue">当前第 {E(latest['id'])} 期</span></p><p>资料与图片来源见各条目 · <a href="#top" data-scroll-top>回到顶部</a></p></div></footer>{''.join(f'<template id="issue-template-{E(k)}">{v}</template>' for k,v in snapshots.items())}<script type="application/json" id="app-data">{app_json}</script><script>{(root/'core.js').read_text()}</script><script>{(root/'interactions.js').read_text()}</script></body></html>'''
 # Strip access/signature parameters from historical source links in every build.
 import re
 html_doc=re.sub(r'([?&]|&amp;)(?:xsec[^=]*|access_token|auth_token|token|signature)=[^&\"<>\s]*', '', html_doc, flags=re.I)
 (root/'index.html').write_text(html_doc)
 print(json.dumps({'issues':len(issues),'education':len(latest['education']['items']),'people':len(latest.get('publicFigures',[])),'creative':len(ideas),'creativeImages':sum(bool(x.get('image',{}).get('localPath')) for x in ideas),'portraitImages':sum(bool(x['portrait'].get('path')) for x in profiles.values()),'embeddedImageElementsIncludingTemplates':html_doc.count('<img '),'bytes':len(html_doc.encode())},ensure_ascii=False))
 return html_doc
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=ROOT);args=parser.parse_args();build(args.root)
