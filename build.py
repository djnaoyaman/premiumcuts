from pathlib import Path
from datetime import date,datetime,time,timedelta,timezone
import json,html,re,shutil,unicodedata,collections,os,hashlib
from urllib.parse import quote
from update_dates import source_modified, japanese_timestamp
from PIL import Image,ImageDraw
from catalog_style import normalize_tracks
P=Path(__file__).parent;D=P/'dist';e=html.escape
SOURCE_MODIFIED = source_modified(P)
origin=os.environ.get('SITE_ORIGIN','https://premium-cuts-listed.mossyelf3.chatgpt.site').rstrip('/')
base_path=os.environ.get('BASE_PATH','').rstrip('/')
titles=['ON THE AIR','SINCERELY','COMMERCIALS','AUDIOSCAPE','JINGLES','COUNSELING','HOLIDAY MUSIC']
subtitles=['ラジオの向こうで、音楽に出会う。','一曲ずつ、気持ちをつないで。','日常の隙間に、小さな音楽を。','音が描く、もうひとつの風景。','短い合図から、次の曲へ。','気分に寄り添う、レコードの時間。','休日には、少し遠くの音楽を。']
# Editorial taglines describe the archive experience, not the mix creator's stated intent.
for path in ['tracks','volumes','features','assets']: (D/path).mkdir(parents=True,exist_ok=True)
# Replace the superseded, out-of-scope catalog completely.
for f in (D/'tracks').glob('*.html'):f.unlink()
for n in ['style.css','fullscreen-art.css','fullscreen-art.js','analytics.js','analytics-privacy.js','app.js','player.css','player.js','back-to-top.js','home-intro.js','about-gallery.js','premium-playback-hint.js','share-page.js','share-page.css']:shutil.copy2(P/'src'/n,D/n)
# Captions describe the artwork, not unverified dates or locations.
about_posters = [
 ('01', 'Paris, 2002', '2002年パリでのNAOYAとSAYAにClassmatesの文字と二人の物語を添えた正方形のポスター'),
 ('02', 'NAOYA', '車窓を眺めるNAOYAの肖像と海外での歩みを英語で組み合わせた正方形のポスター'),
 ('04', 'NAOYA', 'カフェのNAOYAをサーモンピンクとクリーム色で描いたポスター'),
 ('09', 'SAYA', '窓辺のSAYAとMarried in 2013の文字を青とクリーム色で構成したポスター'),
 ('03', 'SAYA', 'SAYAの肖像とInfluenced by Sayaの一文を青とクリーム色で構成した正方形のポスター'),
 ('05', 'SAYA', 'カフェの窓辺のSAYAとフランス留学の一文を組み合わせた青とクリーム色の正方形のポスター'),
 ('06', 'Horloge', '建築の時計をモチーフにした正方形のポスター'),
 ('08', 'Manège', '青空を背景に回転ブランコを描いた正方形のポスター'),
 ('10', 'NAOYA', 'ドレッドヘアのNAOYAの横顔にDJとしての歩みを英語で添えた、クリーム色と深い青のポスター'),
 ('07', 'Marionnettes', '仮面と装飾的な人形を青とクリーム色の文字構成でまとめたポスター'),
 ('11', 'SAYA', 'SAYAの肖像を余白と朱色の帯で構成した正方形のレコードジャケット風アート'),
 ('12', 'SAYA', 'グラスを持つSAYAの肖像と反復する青い文字を組み合わせた正方形のアート'),
 ('13', 'SAYA', 'SAYAの肖像を青とクリーム色の幾何学模様で囲んだ正方形のアート'),
 ('14', 'NAOYA', '通路に立つNAOYAとArt is their playgroundの文字を組み合わせた正方形のアート'),
 ('17', 'SAYA', 'SAYAの肖像を青い縦組みの文字と暖色のアクセントで構成した正方形のアート'),
 ('18', 'Listening to music', '回転遊具を見上げる写真にListening to musicの文字を添えた青とクリーム色の正方形のアート'),
 ('15', 'SUI', '海辺のSUIを青い文字とクリーム色の余白で構成した正方形のアート'),
 ('16', 'SUI', 'SUIの表情を青い文字とサーモンピンクの筆跡で描いた正方形のアート'),
 ('19', 'SUI', 'SUIの肖像にWelcomed SUI in 2016の一文を添えた青とサーモンピンクの正方形のアート'),
 ('20', 'SUI', '両手を広げるSUIとArt is their playgroundの一文を組み合わせた正方形のアート'),
]
# Only the generated poster derivatives are published; originals stay private.
for poster, _, _ in about_posters:
 shutil.copy2(P/f'src/assets/about-poster-{poster}.webp',D/f'assets/about-poster-{poster}.webp')
for asset in (D/'assets').glob('source-*.jpg'):asset.unlink()
corrections={
 ('001','A',10):('Karen Wyman',None,'KALEN WYMAN / NIGHT AND DAY','アーティスト名をKaren Wymanに修正。','https://www.stereo-records.com/detail.php?itemCd=12831'),
 ('001','A',14):(None,'Tuxedo Junction','THE LEADING FIGURES / TUXEDE JUNCTION','曲名をTuxedo Junctionに修正。','https://www.whosampled.com/The-Leading-Figures/covers/'),
 ('002','A',1):('The Peddlers','Irresistible You','PEDDRERS / IRRESISTABLE YOU','アーティスト名と曲名の綴りを修正。','https://www.originals.be/en/originals/9658'),
 ('002','B',11):('Erlon Chaves',None,'EARLON CHAVES / TESTAMENTO','アーティスト名をErlon Chavesに修正。','https://music.apple.com/gb/artist/erlon-chaves/1364970971'),
 ('002','B',13):('Trio Esperança','A Feiticeirinha (Georgy Girl)','TRIO ESPERANCA / GEOGY GIRL','GeogyをGeorgyに修正。ブラジルでの曲名も併記。','https://immub.org/album/bis-jovem-guarda-trio-esperanca'),
 ('003','B',1):('Yehudit Ravitz',None,'JUDIS RAVITZ / TAJ MAHAL','アーティスト名をディスコグラフィーの表記に修正。','https://stereo-ve-mono.com/40707'),
 ('004','B',3):('Łucja Prus',None,'LUCJA PRUS / GLUPI ALBO GRA','アーティスト名・曲名にポーランド語の文字を復元。','https://bibliotekapiosenki.pl/albumy/Prus_Lucja_Lucja_Prus_Wifon_1981/utwory'),
 ('005','B',1):('Lena Horne',None,'RENA HORNE / IT HAD BETTER BE TONIGHT','アーティスト名をLena Horneに修正。','https://music.apple.com/us/song/712244869'),
 ('005','B',13):('Marlene VerPlanck',None,'MARLENE VER PLANCK / MISSION IMPOSSIBLES','アーティスト名をMarlene VerPlanck、曲名をMission: Impossibleに修正。','https://s5da5ef0c5a91241a.jimcontent.com/download/version/1762794556/module/12340829021/name/20250317_Findbuch%20Sammlung%20Hazy%20Osterwald_LRA%20109.pdf'),
 ('006','A',5):('Alma Cogan',None,'ALMA KOGAN / I FEEL FINE','アーティスト名をAlma Coganに修正。','https://music.apple.com/us/song/695968643'),
 ('007','B',6):(None,'Montreal East','NICK AYOUB / MONTRIAL EAST','曲名をMontreal Eastに修正。','https://citizenfreak.com/titles/266017-ayoub-nick-quintet-the-montreal-scene'),
 ('007','B',1):('Serge Gainsbourg','Comment trouvez-vous ma sœur?','S. GAINSBOURG / COMMENT TROUVEZ-VOUZ MA SEUR?','アーティストの略記を展開し、フランス語の綴りを整形。',None),
}
# Ambiguous readings stay explicit. No silent identification from a similar name.
pending={key:'アーティスト・曲名・収録版を確認中。' for key in [('001', 'A', 11), ('001', 'A', 15), ('001', 'B', 4), ('001', 'B', 1), ('003', 'B', 2), ('005', 'A', 3), ('005', 'A', 13), ('005', 'B', 4), ('005', 'B', 5), ('006', 'A', 11), ('006', 'B', 6), ('006', 'B', 11), ('006', 'B', 15), ('007', 'A', 7), ('007', 'B', 5), ('007', 'B', 13)]}
# Fix key positions after explicit source position checks.
# Montreal East is side B 5, not 6 (Hawksworth is 4).
corrections[('007','B',5)]=corrections.pop(('007','B',6));pending.pop(('007','B',5))
counts=collections.defaultdict(int);tracks=[]
for line in (P/'selection.tsv').read_text().splitlines():
 v,side,artist,title=line.split('\t');counts[(v,side)]+=1;n=counts[(v,side)];key=(v,side,n)
 raw=artist.upper()+' / '+title.upper();note=None;source=None;status='transcribed'
 if key in corrections:
  a,t,raw,note,source=corrections[key];artist=a or artist;title=t or title;status='corrected'
 if key==('005','B',13): title='Mission: Impossible'
 if key==('001','A',15):artist='The Lipstics';title='Bim Ba Ba Bi Baaa'
 if key==('001','B',4):artist='Via Szbaba'
 if key in pending:note=pending[key];status='pending'
 if key==('003','A',5):raw='MARJU KUIT / MARTSIS MAI';artist='Marju Kuut';note='アーティストの綴りをMarju Kuutに修正。曲の歌唱名義・版は要照合。';source='https://www.jazzkaar.ee/jazzkaar-lopetab-kevadhooaja-marju-kuudiga/';status='pending'
 tracks.append(dict(id=f'{v}-{side.lower()}-{n:02}',volume=v,side=side,position=n,artist=artist,title=title,original=raw,status=status,note=note,source=source))
volumes=[dict(id=f'{i:03}',title=t,tagline=subtitles[i-1],count=sum(x['volume']==f'{i:03}' for x in tracks),a=counts[(f'{i:03}','A')],b=counts[(f'{i:03}','B')]) for i,t in enumerate(titles,1)]
# The numbered mix-CD series is distinct from the three-digit cassette series.
for t in tracks:t['format']='tape'
for v in volumes:
 v.update(format='tape',display_code='TAPE '+v['id'],pattern=int(v['id']))
tape_volumes=volumes.copy()
cd_data=json.loads((P/'cd_catalog.json').read_text())
cd_volumes=cd_data['volumes']
for artwork_index,v in enumerate(cd_volumes,8):v['pattern']=artwork_index
volumes+=cd_volumes
tracks+=cd_data['tracks']
normalize_tracks(tracks)
research=json.loads((P/'research.json').read_text())
editorial_updates=json.loads((P/'editorial_updates.json').read_text())
research['articles']+=editorial_updates['articles']
research['updated']=max(research['updated'],editorial_updates['updated'])
articles={tid:a for a in research['articles'] for tid in a['ids']}
track_by_id={t['id']:t for t in tracks}
players=dict(research.get('players',{}))
for a in research['articles']:
 if a.get('youtube'):
  for tid in a['ids']:players[tid]=a['youtube']


# Explicit recording sources supplied after the editorial research pass.
audio_sources=json.loads((P/'audio_sources.json').read_text())
players.update(audio_sources)
# Separate official external music pages from the existing in-site player.
official_listening=json.loads((P/'official_listening.json').read_text())
assert set(official_listening)<=set(track_by_id)
assert all(tid not in players and not articles.get(tid,{}).get('reference_audio') for tid in official_listening)
assert all(x['url'].startswith('https://') and x['duration'] and x['verified_at'] and x['evidence'] for x in official_listening.values())
assert len({x['url'] for x in official_listening.values()})==len(official_listening)
def external_listening(t):
 ref=official_listening.get(t['id'])
 if not ref:return ''
 youtube=ref['url'].startswith('https://www.youtube.com/watch?v=')
 link_label='YouTubeで聴く' if youtube else '公式配信ページを開く'
 return (f'<section class="song-editorial pc-listen-card" id="official-listen" aria-label="公式配信先">'
         f'<div><span class="eyebrow">OFFICIAL LISTENING LINK</span><h2>公式配信先</h2>'
         f'<p>{e(ref["provider"])} · {e(ref["release"])} · {e(ref["duration"])}</p>'
         f'<p>外部の公式楽曲ページへ移動します。サイト内再生とは別のリンクです。</p></div>'
         f'<div><a class="text-link" href="{e(ref["url"])}" target="_blank" rel="noopener noreferrer">{e(link_label)} ↗</a></div></section>')
def external_updates():
 if not official_listening:return ''
 ordered=sorted(official_listening,key=lambda tid:datetime.fromisoformat(official_listening[tid]['verified_at']),reverse=True)
 rows=''.join(f'<li class="official-listening-row" data-official-track-id="{e(tid)}"><a class="audio-update-track" href="/tracks/{e(tid)}.html#official-listen"><strong>{e(track_by_id[tid]["title"])}</strong><span>{e(track_by_id[tid]["artist"])}</span></a><time datetime="{e(official_listening[tid]["verified_at"])}">{e(japanese_timestamp(official_listening[tid]["verified_at"]))}</time></li>' for tid in ordered)
 youtube_count=sum(official_listening[tid]["url"].startswith("https://www.youtube.com/watch?v=") for tid in ordered)
 return f'<section class="latest-audio wrap" id="official-listening-updates"><div class="latest-audio-meta"><h2>公式視聴リンクの追加</h2><span>YouTube · {youtube_count}曲 / その他 · {len(ordered)-youtube_count}曲</span></div><ol class="latest-audio-list">{rows}</ol></section>'


# Current, dated audio additions only. A verified historical date belongs to
# the track placement; later source replacements don't change its first date.
JST=timezone(timedelta(hours=9))
def audio_stamp(stamp):
 dt=datetime.fromisoformat(stamp)
 if dt.utcoffset() is None:raise ValueError('Audio update dates require a time zone')
 return dt.astimezone(JST)

audio_by_date={}
audio_history=json.loads((P/'audio_history.json').read_text())
seen_historical=set()
for batch in audio_history:
 day=date.fromisoformat(batch['date'])
 for tid in batch['track_ids']:
  if tid not in track_by_id or tid in seen_historical:
   raise ValueError(f'Invalid or duplicate historical audio addition: {tid}')
  seen_historical.add(tid)
  if players.get(tid,{}).get('id'):
   audio_by_date[tid]=(datetime.combine(day,time.min,JST),False,day.isoformat())
for entry in json.loads((P/'audio_updates.json').read_text()):
 tid=entry['track_id'];stamp=entry['updated_at'];dt=audio_stamp(stamp)
 if tid not in track_by_id:raise ValueError('Audio update references a track outside the fixed archive')
 before=audio_by_date.get(tid)
 if players.get(tid,{}).get('id')==entry['video_id'] and (not before or not before[1] or dt>before[0]):
  audio_by_date[tid]=(dt,True,stamp)
dated_audio=sorted(audio_by_date,key=lambda tid:audio_by_date[tid][0],reverse=True)
audio_day=lambda tid:audio_by_date[tid][0].date()
def day_label(day):return f'{day.year}年{day.month}月{day.day}日'
def audio_row(tid,show_date=True):
 track=track_by_id[tid]
 dt,precise,stamp=audio_by_date[tid]
 label=japanese_timestamp(stamp) if precise else day_label(dt.date())+' JST'
 # Day headings supply the date for archive rows without a known clock time.
 stamp_node=f'<time datetime="{e(stamp)}">{e(label)}</time>' if show_date else ''
 return (f'<li class="audio-update-row" data-track-id="{e(tid)}" data-added-date="{dt.date()}">'
         f'<a class="audio-update-track" href="/tracks/{e(tid)}.html"><strong>{e(track["title"])}</strong>'
         f'<span>{e(track["artist"])}</span></a>{stamp_node}</li>')

def latest_audio_notice():
 if not dated_audio:return ''
 return ('<section class="latest-audio wrap" id="latest-audio" aria-labelledby="latest-audio-title">'
         '<div class="latest-audio-meta"><h2 id="latest-audio-title">最新の音源追加</h2>'
         '<a class="text-link" href="/update/">音源追加の履歴 · Update</a></div>'
         '<ol class="latest-audio-list">'+''.join(audio_row(tid) for tid in dated_audio[:3])+'</ol></section>')

def audio_history_sections():
 days=collections.defaultdict(list)
 for tid in dated_audio:days[audio_day(tid)].append(tid)
 return ''.join(
  f'<section class="audio-history-day" aria-labelledby="audio-day-{day}">'
  f'<h2 id="audio-day-{day}"><time datetime="{day}">{day_label(day)}</time></h2>'
  '<ol class="audio-history-list">'+''.join(audio_row(tid,show_date=audio_by_date[tid][1]) for tid in tids)+'</ol></section>'
  for day,tids in days.items()
 ) or '<p>追加日を確認できた音源はまだありません。</p>'

# Derived selections are a separate catalog, never appended to Songs.
myspin=json.loads((P/'myspin.json').read_text())
assert all(t['id'].startswith('myspin-') for t in myspin)
assert not set(track_by_id).intersection(t['id'] for t in myspin)
assert len({t['id'] for t in myspin})==len(myspin)
features=json.loads((P/'features.json').read_text())
essentials=features['essentials']
essential_tracks=[track_by_id[i] for i in essentials['track_ids']]
essential_count=len(essential_tracks)
assert essential_count==len(essentials['track_ids'])==len({players[t['id']]['id'] for t in essential_tracks})
essential_videos={players[t['id']]['id'] for t in essential_tracks}
remix_ids=set(features.get('remix',{}).get('track_ids',[]))
assert not remix_ids.intersection(essentials['track_ids'])
for t in tracks:
 t['remix']=t['id'] in remix_ids
 t['essentials']=t['id'] in players and players[t['id']]['id'] in essential_videos

def feature_badges(t):
 return ('<a class="essential-badge" href="/features/essentials.html">ESSENTIALS ↗</a>' if t['essentials'] else '')+('<a class="essential-badge remix-badge" href="/tracks.html?feature=remix">REMIX ↗</a>' if t.get('remix') else '')

def position_label(t):
 return f"{t['side']}{t['position']:02}" if t['format']=='tape' else f"{t['side']} · {t['position']:02}"
def location_label(t):
 return f"Side {t['side']} · {t['position']:02}" if t['format']=='tape' else f"Disc {t['disc']} · {t['position']:02}"

# Interludes are not counted as named songs. Their original positions are retained.
marks={
 '001':{'A':{0:['intro — tuning'],12:['intermission — on the air 1']},'B':{0:['intermission — on the air 2'],13:['outro — off the air'],15:['chao']}},
 '002':{'A':{0:['intro'],16:['intermission']},'B':{11:['intermission'],17:['outro']}},
 '003':{'A':{0:['OPENING SHOW'],8:['COMMERCIAL'],14:['THE MIDDLE']},'B':{10:['COMMERCIAL'],17:['CLOSING SHOW']}},
 '004':{'A':{0:['BREAK 1']},'B':{0:['BREAK 2'],12:['BREAK 3'],15:['AUDIOSCAPE']}},
 '005':{'A':{0:['JINGLE 1'],9:['JINGLE 2'],17:['JINGLE 3']},'B':{0:['JINGLE 4'],6:['JINGLE 5'],16:['JINGLE 6']}},
 '006':{'A':{0:['counseling 1'],13:['counseling 2'],16:['counseling 3']},'B':{11:['counseling 4'],14:['counseling 5']}},
 '007':{'A':{0:['JINGLE'],8:['JINGLE'],17:['JINGLE']},'B':{4:['JINGLE'],13:['JINGLE']}}}
public_tracks=[{k:v for k,v in t.items() if k in {'id','volume','side','position','artist','title','format','disc','mix_marker','essentials','remix'}} for t in tracks]
(D/'data.js').write_text('const TRACKS='+json.dumps(public_tracks,ensure_ascii=False)+';\nconst VOLUMES='+json.dumps(volumes,ensure_ascii=False)+';')
(D/'data.js').write_text((D/'data.js').read_text()+'\nconst PREMIUM_ESSENTIAL_IDS='+json.dumps(essentials['track_ids'])+';')
(D/'data.js').write_text((D/'data.js').read_text()+'\nconst PREMIUM_AUDIO='+json.dumps([dict(id=t['id'],volume=t['volume'],title=t['title'],artist=t['artist'],videoId=players[t['id']]['id'],url=players[t['id']]['url']) for t in tracks if t['id'] in players],ensure_ascii=False)+';')
(P/'catalog.json').write_text(json.dumps({'volumes':volumes,'tracks':public_tracks,'markers':marks},ensure_ascii=False,indent=2))
(P/'tracks.json').unlink(missing_ok=True)

(D/'data.js').write_text((D/'data.js').read_text()+'\nconst PREMIUM_MYSPIN='+json.dumps(myspin,ensure_ascii=False)+';')
one_note_feature=json.loads((P/'one_note_samba.json').read_text())
listening_features={'one-note-samba':{'label':'One Note Samba','ids':[v['id'] for v in one_note_feature['versions']]}}
assert listening_features['one-note-samba']['ids']==[t['id'] for t in myspin if t['id'] in listening_features['one-note-samba']['ids']]
(D/'data.js').write_text((D/'data.js').read_text()+'\nconst PREMIUM_LISTENING_FEATURES='+json.dumps(listening_features,ensure_ascii=False)+';')

asset_version=hashlib.sha256(''.join((P/n).read_text() for n in ['build.py','share_metadata.py','update_dates.py','scripts/render_social_cards.py','about_profile.json','myspin.json','one_note_samba.json','spinout_features.py','features.json','artwork.py','catalog_style.py','cd_catalog.json','research.json','audio_sources.json','official_listening.json','audio_updates.json','audio_history.json','editorial_updates.json','src/app.js','src/fullscreen-art.js','src/fullscreen-art.css','src/player-shell.html','src/analytics.js','src/analytics-privacy.js','src/back-to-top.js','src/home-intro.js','src/about-gallery.js','src/player.js','src/premium-playback-hint.js','src/player.css','src/style.css','src/share-page.js','src/share-page.css']).encode()).hexdigest()[:12]
# Public-only catalog snapshots let open players receive newly published sources.
public_audio=[dict(id=t['id'],volume=t['volume'],title=t['title'],artist=t['artist'],videoId=players[t['id']]['id'],url=players[t['id']]['url']) for t in tracks if t['id'] in players]
# Label data is separate from fixed catalog/audio records. Release year is not production year.
art_metadata={t['id']:dict(releaseYear=articles.get(t['id'],{}).get('year'),pressCountry=articles.get(t['id'],{}).get('press_country'),genre=articles.get(t['id'],{}).get('genre')) for t in tracks if t['id'] in players}
art_metadata.update({t['id']:dict(releaseYear=t.get('year'),pressCountry=None,genre=None) for t in myspin if t.get('videoId')})
(D/'data.js').write_text((D/'data.js').read_text()+'\nconst PREMIUM_ART='+json.dumps(art_metadata,ensure_ascii=False)+';')
(D/'catalog-public.json').write_text(json.dumps(dict(version=asset_version,tracks=public_tracks,volumes=volumes,audio=public_audio,myspin=myspin,listening_features=listening_features),ensure_ascii=False))
(D/'version.json').write_text(json.dumps(dict(version=asset_version,audio_count=len({t['videoId'] for t in public_audio}))))
def head(title,desc,path='/'):
 return f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><script defer src="/mina-routes.js?v={asset_version}"></script><script defer src="/analytics-privacy.js?v={asset_version}"></script><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{origin}{path}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{origin}{path}"><meta property="og:image" content="{origin}/og.png"><meta property="og:locale" content="ja_JP"><meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#f2e8d7"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="stylesheet" href="/style.css?v={asset_version}"><link rel="stylesheet" href="/player.css?v={asset_version}"><link rel="stylesheet" href="/fullscreen-art.css?v={asset_version}"><script defer src="/data.js?v={asset_version}"></script><script defer src="/analytics.js?v={asset_version}"></script><script defer src="/app.js?v={asset_version}"></script><script defer src="/back-to-top.js?v={asset_version}"></script><script defer src="/home-intro.js?v={asset_version}"></script><script defer src="/about-gallery.js?v={asset_version}"></script><script defer src="/player.js?v={asset_version}"></script><script defer src="/fullscreen-art.js?v={asset_version}"></script><script defer src="/premium-playback-hint.js?v={asset_version}"></script><link rel="stylesheet" href="/share-page.css?v={asset_version}"><script defer src="/share-page.js?v={asset_version}"></script></head>'''
def header(active=''):
 return '<a class="skip" href="#main">本文へ</a><header><a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><svg class="asterisk-icon" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><path d="M32 3v58M3 32h58M11.5 11.5l41 41M11.5 52.5l41-41" fill="none" stroke="currentColor" stroke-width="3"/></svg></span><span>Premium Cuts<br><b>Listed.</b></span></a><nav aria-label="メインナビゲーション">'+''.join(f'<a class="{"selected" if k==active else ""}" href="{u}">{n}</a>' for k,u,n in [('volumes','/#collection','Works'),('tracks','/tracks.html','Songs'),('essentials','/features/essentials.html','Essentials'),('remix','/tracks.html?feature=remix','Remix'),('myspin','/my-spin.html','Spinout'),('about','/about.html','About')])+'</nav><span class="header-meta">LES BONNES<br>VIBRATIONS.</span></header>'
def footer():return (P/'src/player-shell.html').read_text()+'<footer><a class="footer-logo" href="/">Premium Cuts Listed<span>Une collection de bonnes vibrations.</span></a><p>Selection & mix by Masanori Suzuki &amp; Me</p><p class="site-updated">最終更新：<time datetime="'+SOURCE_MODIFIED+'">'+japanese_timestamp(SOURCE_MODIFIED)+'</time></p><a href="#top">ページの上へ ↑</a></footer>'
def tile(v):
 description='SIDE A + SIDE B' if v['format']=='tape' else ('2 DISCS' if len(v['discs'])>1 else 'TRACKLIST')
 return f'''<article class="volume-card"><a href="/volumes/{v['id']}.html"><div class="card-meta"><span>PREMIUM CUTS</span><span>{v['display_code']}</span></div><h3>{e(v['title'])}<span>↗</span></h3><div class="card-bottom"><span>{description}</span><span>{v['count']} ENTRIES</span></div></a></article>'''
def row(t):
 badge=f'<span class="mix-marker">{e(t["mix_marker"])}</span>' if t.get('mix_marker') else ''
 play=f'<button type="button" class="pc-inline-play" data-play-id="{t["id"]}" data-play-scope="volume:{t["volume"]}" aria-label="{e(t["title"])}を再生">▶</button>' if t['id'] in players else ''
 return f'''<li class="track-row" data-id="{t['id']}"><span class="track-pos">{position_label(t)}</span><a class="track-main" href="/tracks/{t['id']}.html"><strong>{e(t['title'])}</strong><span>{e(t['artist'])}</span>{badge}</a>{feature_badges(t)}{play}<a class="row-arrow" href="/tracks/{t['id']}.html" aria-label="{e(t['title'])}の詳細">↗</a></li>'''
N=len(tracks)
home=head('Premium Cuts Listed — World Wide Music.','Masanori SuzukiのPremium Cuts。その収録曲だけを、作品と曲順からたどる音楽アーカイブ。')+'<body id="top">'+header('volumes')+f'''<main id="main"><section class="hero wrap"><div class="hero-top"><span class="eyebrow">THE PREMIUM CUTS ARCHIVE</span><span class="eyebrow">JAZZ, BRASIL, FRENCH & MANY MORE</span></div><div class="hero-content hero-type"><h1><span>Premium Cuts</span><i>Listed.</i></h1><div class="hero-type-footer"><p class="hero-jp">音楽の世界は広かった。<br><span lang="en">World Wide Music.</span></p><div><p class="hero-copy">鈴木雅尭の「Premium Cuts」で出会った音楽を。<br>作品を開き、曲順をたどり、好きな一曲を見つける。</p><a class="round-link" href="#collection">レコード棚をのぞく <span>↓</span></a></div></div></div><div class="hero-bottom"><span class="hero-credits"><span>MIXED BY MASANORI SUZUKI</span><span>EDIT BY DJ NAOYAMAN ( NAOYA MIYAZAKI )</span></span><span>07 TAPES + 15 MIX CDS &nbsp; / &nbsp; {N} ENTRIES</span></div></section>{latest_audio_notice()}{external_updates()}<section class="collection wrap" id="collection"><div class="section-heading"><div><span class="eyebrow">LA COLLECTION</span><h2>テープから、<i>ひらく。</i></h2></div><p>カセットとMIX CD。<br>番号が同じでも、別々の作品として。</p></div><div class="collection-label">MIX TAPES / 001—007</div><div class="volume-grid">'''+''.join(tile(v) for v in tape_volumes)+'''</div><div class="section-heading cd-section-heading"><div><span class="eyebrow">LES MIX CDS / #00—#14</span><h2>CDから、<i>ひらく。</i></h2></div><p>カセットとは異なる15タイトル。<br>ディスクごとの曲順で。</p></div><div class="volume-grid">'''+''.join(tile(v) for v in cd_volumes)+f'''</div><a class="index-card songs-index" href="/all-tracks.html"><span class="eyebrow">INDEX DES MORCEAUX</span><strong>すべての曲を<br><i>ひとつの棚に。</i></strong><span class="index-number">{N+len(myspin)}<small>曲目</small></span><span class="index-bottom">曲名・アーティストから探す <b>↗</b></span></a></section><section class="essentials-teaser wrap"><div><span class="eyebrow">FEATURE 01 / SELECTED BY DJ NAOYAMAN</span><h2>Premium Cuts<br><i>Essentials.</i></h2><p>Premium Cutsへの入口に。<br>DJ Naoyamanが選んだ、決定版のセレクション。</p><a class="text-link" href="/features/essentials.html">特集をひらく ↗</a></div><a class="essentials-summary" href="/features/essentials.html" aria-label="Premium Cuts Essentials 特集へ"><span>{essential_count} ESSENTIAL RECORDINGS ↗</span></a></section><section class="about-strip wrap"><span class="star" aria-hidden="true"><svg class="asterisk-icon" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><path d="M32 3v58M3 32h58M11.5 11.5l41 41M11.5 52.5l41-41" fill="none" stroke="currentColor" stroke-width="3"/></svg></span><div><span class="eyebrow">À PROPOS</span><h2>もう一度、聴きたくて。</h2><p>この棚に並ぶのは「Premium Cuts」の収録曲だけ。<br>まずは曲目と曲順を。音楽の背景や映像は、一曲ずつ大切に。</p><a class="text-link" href="/about.html">このアーカイブについて ↗</a></div></section></main>'''+footer()+'</body></html>'
(D/'index.html').write_text(home)
update_page_folder=D/'update'
update_page_folder.mkdir(exist_ok=True)
update_page=head('Update | Premium Cuts Listed','Premium Cuts Listedに追加した音源を、追加日が新しい順にたどる履歴。','/update/')+'<body id="top">'+header()+f'''<main id="main" class="wrap audio-history"><h1>Update</h1><p class="audio-history-lead">追加日を確認できた音源を、新しい順に掲載しています。日付は日本時間です。</p><p class="audio-history-count">掲載 {len(dated_audio)} 曲</p>{audio_history_sections()}{external_updates()}<p class="audio-history-return"><a class="text-link" href="/#latest-audio">トップの最新3曲へ</a></p></main>'''+footer()+'</body></html>'
(update_page_folder/'index.html').write_text(update_page)

for v in tape_volumes:
 vid=v['id'];i=int(vid)
 page=head('Premium Cuts '+vid+' '+v['title']+' | Premium Cuts Listed',f'Premium Cuts {vid} {v["title"]}の収録曲一覧。Side AとSide Bの曲順から音楽をたどる。','/volumes/'+vid+'.html')+'<body id="top">'+header('volumes')+f'''<main id="main" class="wrap"><div class="breadcrumb"><a href="/#collection">作品一覧</a><span> / </span>PREMIUM CUTS {vid}</div><section class="volume-hero"><div class="volume-intro"><span class="eyebrow">MIXED BY MASANORI SUZUKI</span><h1>{e(v['title'])}<span>Premium Cuts {vid}</span></h1><p>{subtitles[i-1]}</p><div class="volume-stats"><span><b>{v['count']}</b> 曲目</span><span>SIDE A <b>{v['a']}</b></span><span>SIDE B <b>{v['b']}</b></span></div><div class="pills"><a href="#side-a">Side A ↓</a><a href="#side-b">Side B ↓</a></div></div></section><div class="record-layout"><aside class="record-sidebar"><span class="eyebrow">DANS CETTE MIXTAPE</span><a href="#side-a">Side A <span>{v['a']:02}</span></a><a href="#side-b">Side B <span>{v['b']:02}</span></a><p>曲名を選ぶと、<br>個別ページへ進めます。</p></aside><div class="track-sides">'''
 for side in ['A','B']:
  seq=[x for x in tracks if x['volume']==vid and x['side']==side];m=marks[vid][side]
  page+=f'<section class="side-section" id="side-{side.lower()}"><div class="side-heading"><h2>Side <i>{side}.</i></h2><span>{len(seq):02} ENTRIES</span></div><ol class="side-list">'
  for t in seq:
   for mark in m.get(t['position']-1,[]):page+=f'<li class="interlude"><span><svg class="asterisk-icon" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><path d="M32 3v58M3 32h58M11.5 11.5l41 41M11.5 52.5l41-41" fill="none" stroke="currentColor" stroke-width="3"/></svg></span>{e(mark)}</li>'
   page+=row(t)
  for mark in m.get(len(seq),[]):page+=f'<li class="interlude"><span><svg class="asterisk-icon" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><path d="M32 3v58M3 32h58M11.5 11.5l41 41M11.5 52.5l41-41" fill="none" stroke="currentColor" stroke-width="3"/></svg></span>{e(mark)}</li>'
  page+='</ol></section>'
 page+='</div></div><nav class="volume-pagination" aria-label="前後の作品">'
 if i>1:page+=f'<a href="/volumes/{i-1:03}.html">← {i-1:03} {titles[i-2]}</a>'
 else:page+='<a href="/#collection">← 作品一覧</a>'
 if i<7:page+=f'<a href="/volumes/{i+1:03}.html">{i+1:03} {titles[i]} →</a>'
 else:page+='<a href="/tracks.html">全曲一覧 →</a>'
 page+='</nav></main>'+footer()+'</body></html>';(D/f'volumes/{vid}.html').write_text(page)
# CD pages preserve one sequence per disc; no cassette sides are inferred.
for v in cd_volumes:
 vid=v['id'];seq=[t for t in tracks if t['volume']==vid]
 page=head(v['display_code']+' '+v['title']+' | Premium Cuts Listed',v['title']+'の収録曲をディスク順にたどる。','/volumes/'+vid+'.html')+'<body id="top">'+header('volumes')+f'''<main id="main" class="wrap"><div class="breadcrumb"><a href="/#collection">作品一覧</a> / {v['display_code']}</div><section class="volume-hero"><div class="volume-intro"><span class="eyebrow">MIXED BY MASANORI SUZUKI</span><h1>{e(v['title'])}<span>Premium Cuts {v['display_code']}</span></h1><p>一つのMIXを、一曲ずつ。</p><div class="volume-stats"><span><b>{v['count']}</b> 曲目</span><span><b>{len(v['discs'])}</b> DISC(S)</span></div><div class="pills">'''
 for disc in v['discs']:page+=f'<a href="#disc-{disc}">Disc {disc} ↓</a>'
 page+='</div></div></section><div class="cd-track-sides">'
 for disc in v['discs']:
  disk=[t for t in seq if t['disc']==disc]
  page+=f'<section class="side-section" id="disc-{disc}"><div class="side-heading"><h2>Disc <i>{disc}.</i></h2><span>{len(disk):02} ENTRIES</span></div><ol class="side-list">'+''.join(row(t) for t in disk)+'</ol></section>'
 page+='</div><nav class="volume-pagination" aria-label="作品一覧"><a href="/#collection">← 作品一覧</a><a href="/tracks.html?volume='+vid+'">この作品の全曲を検索 →</a></nav></main>'+footer()+'</body></html>'
 (D/f'volumes/{vid}.html').write_text(page)
# Source-backed editorial articles share explicit entry IDs; titles alone never merge recordings.
def reference_player(t):
 ref=articles.get(t['id'],{}).get('reference_audio')
 if not ref:return ''
 video_id=ref['url'].split('v=')[-1]
 return f'''<section id="listen" class="song-editorial pc-listen-card reference-audio" aria-label="この曲を聴く"><div><span class="eyebrow">REFERENCE RECORDING</span><h2>この曲を聴く</h2><p>{e(t['artist'])} / {e(t['title'])}</p><p>指定の参考音源。動画の配信クレジット：{e(ref['artist'])} · {e(ref['credit'])}</p></div><div><button type="button" class="pc-play-button" data-reference-video="{e(video_id)}" data-reference-track="{e(t['id'])}" data-reference-title="{e(t['title'])}" data-reference-artist="{e(t['artist'])}">▶ この曲を聴く</button><p><a class="text-link" href="{e(ref['url'])}" target="_blank" rel="noopener noreferrer">YouTubeで開く ↗</a></p></div></section>'''

def player(t):
 video=players.get(t['id'])
 if not video:return reference_player(t)
 return f'<section id="listen" class="song-editorial pc-listen-card" aria-label="この曲を聴く"><div><span class="eyebrow">ÉCOUTER CE MORCEAU</span><h2>この曲を聴く</h2><p>共通プレーヤーで再生。音楽を聴きながら、曲の背景を。</p><p>{e(video.get("note",""))}</p></div><div><button class="pc-play-button" type="button" data-play-id="{t["id"]}" data-play-scope="volume:{t["volume"]}">▶ この曲を聴く</button><p><a class="text-link" href="{e(video["url"])}" target="_blank" rel="noopener noreferrer">YouTubeで開く ↗</a></p></div></section>'
def editorial(t):
 a=articles.get(t['id'])
 if not a:return ''
 def refs(nums):return ''.join(f' <a class="cite" href="#reference-{n}" aria-label="出典{n}">[{n}]</a>' for n in nums)
 out='<article class="song-editorial"><span class="eyebrow">NOTES DE POCHETTE</span><h2 class="song-catch">'+e(a['catch'])+'</h2><p class="song-lead">'+e(a['intro'])+'</p><dl class="research-facts">'
 for label,value in [('発売年',str(a['year'])+'年' if a.get('year') else '未確定'),('国・活動圏',a['country']),('参照盤の発売国',a['press_country']),('ジャンルの手がかり',a['genre']),('参照したレコード',a['release']),('制作・録音年',a.get('recorded','未確認'))]:out+='<div><dt>'+label+'</dt><dd>'+e(value)+'</dd></div>'
 out+='</dl>'
 if a.get('note'):out+='<p class="research-note">'+e(a['note'])+'</p>'
 for heading,body,nums in a['sections']:out+='<section class="editorial-section"><h3>'+e(heading)+'</h3><p>'+e(body)+refs(nums)+'</p></section>'
 out+='<p class="research-note">聴き方の提案は、この曲を楽しむための鑑賞ガイドです。</p><section class="editorial-section"><span class="eyebrow">ÉCOUTER ENCORE</span><h3>関連曲を、棚の中から。</h3><div class="related-cuts">'
 for tid,reason in a['related']:
  x=track_by_id[tid];out+=f'<a href="/tracks/{tid}.html"><strong>{e(x["title"])}</strong><span>{e(x["artist"])}</span><small>{e(reason)}</small><b aria-hidden="true">↗</b></a>'
 out+='</div></section>'
 appearances=[track_by_id[x] for x in a['ids'] if x!=t['id']]
 if appearances:
  out+='<section class="editorial-section"><h3>ほかの収録先</h3><ul>'
  for x in appearances:
   v=next(v for v in volumes if v['id']==x['volume']);out+=f'<li><a href="/tracks/{x["id"]}.html">{e(v["display_code"])} {e(v["title"])} / {location_label(x)} ↗</a></li>'
  out+='</ul></section>'
 out+='<section class="research-sources"><span class="eyebrow">SOURCES & REPÈRES</span><h3>出典と資料メモ</h3><p>年は確認できた最も早い発売年を採用。活動国と盤の発売国、再発年は分けて記録しています。</p><ol>'
 for n,s in enumerate(a['sources'],1):out+=f'<li id="reference-{n}"><a href="{e(s["url"])}" target="_blank" rel="noopener noreferrer">{e(s["label"])} ↗</a><p>{e(s["note"])}</p></li>'
 return out+'</ol><p class="research-note">資料確認日 '+research['updated']+' · 解説は確認資料の範囲で更新します。</p></section></article>'
# Every entry keeps a fixed URL. Original cassette entry URLs stay unchanged.
for t in tracks:
 v=next(x for x in volumes if x['id']==t['volume']);same=[x for x in tracks if x['volume']==t['volume'] and x['side']==t['side']];pos=same.index(t)
 title=t['title'];loc=location_label(t);status=''
 marker=f'<span class="mix-marker">{e(t["mix_marker"])}</span>' if t.get('mix_marker') else ''
 artist=f'<a class="artist-link" href="/tracks.html?artist={quote(t["artist"],safe="")}">{e(t["artist"])} <span>↗</span></a>' if not t['artist'].startswith('アーティスト未') else '<p class="artist-link">アーティスト未確認</p>'
 page=head(title+' — '+t['artist']+' | Premium Cuts '+v['display_code']+' / '+loc+' | Premium Cuts Listed',t['artist']+'「'+title+'」。'+v['display_code']+' '+v['title']+'の収録曲。','/tracks/'+t['id']+'.html')+'<body id="top">'+header('tracks')+f'''<main id="main" class="wrap song-page"><div class="breadcrumb"><a href="/volumes/{t['volume']}.html">{v['display_code']} {e(v['title'])}</a> / {loc}</div><section class="song-hero"><div><span class="eyebrow">PREMIUM CUTS {v['display_code']} / {loc}</span><h1>{e(title)}</h1>{artist}{marker}{feature_badges(t)}</div><a class="song-work-link text-link" href="/volumes/{t['volume']}.html" aria-label="収録作品{e(v['title'])}へ"><span>{v['display_code']} / {e(v['title'])} ↗</span></a></section><section class="song-info"><div><span class="eyebrow">DANS LA COLLECTION</span></div><dl><div><dt>収録作品</dt><dd><a href="/volumes/{t['volume']}.html">Premium Cuts {v['display_code']}<br>{e(v['title'])} ↗</a></dd></div><div><dt>収録位置</dt><dd>{loc}</dd></div><div><dt>アーティスト</dt><dd>{e(t['artist'])}</dd></div></dl></section>'''
 if t['id'] in players or articles.get(t['id'],{}).get('reference_audio'):
  page=page.replace('<section class="song-info">',player(t)+'<section class="song-info">',1)
  page=page.replace(artist+marker+feature_badges(t)+'</div>',artist+marker+feature_badges(t)+'<p><a class="text-link" href="#listen">▶ この曲を聴く</a></p></div>',1)
 if t["id"] in official_listening:
  page=page.replace('<section class="song-info">',external_listening(t)+'<section class="song-info">',1)
 page+=editorial(t)
 page+=f'<div class="song-source"><a class="text-link" href="/volumes/{t["volume"]}.html">この作品のトラックリストを見る ↗</a></div><nav class="song-pagination" aria-label="前後の曲">'
 if pos>0:
  prev=same[pos-1];page+=f'<a href="/tracks/{prev["id"]}.html"><span>← PREVIOUS CUT</span><strong>{e(prev["title"])}</strong><small>{e(prev["artist"])}</small></a>'
 else:page+=f'<a href="/volumes/{t["volume"]}.html"><span>← TRACKLIST</span><strong>作品の曲目へ</strong></a>'
 if pos<len(same)-1:
  nxt=same[pos+1];page+=f'<a href="/tracks/{nxt["id"]}.html"><span>NEXT CUT →</span><strong>{e(nxt["title"])}</strong><small>{e(nxt["artist"])}</small></a>'
 else:page+=f'<a href="/volumes/{t["volume"]}.html"><span>TRACKLIST →</span><strong>作品の曲目へ</strong></a>'
 page+='</nav></main>'+footer()+'</body></html>';(D/'tracks'/f'{t["id"]}.html').write_text(page)
# A fully usable HTML list remains available with JavaScript disabled.
page=head('すべての曲 | Premium Cuts Listed',f'Premium Cutsの{N}曲目を作品、曲名、アーティストから検索。','/tracks.html')+'<body id="top">'+header('tracks')+f'''<main id="main" class="wrap catalog-page"><nav id="songs-scroll-nav" class="songs-scroll-nav" aria-label="ページ内の移動" hidden><button id="songs-back-to-top" type="button" data-scroll-edge="top" aria-label="ページの先頭へ戻る">↑</button><output aria-hidden="true">0%</output><input type="range" min="0" max="100" step="1" value="0" aria-label="ページ内の現在位置" orient="vertical"><button type="button" data-scroll-edge="bottom" aria-label="ページの最下部へ移動">↓</button></nav><nav class="breadcrumb" aria-label="パンくず"><a href="/">HOME</a> / <span id="catalog-breadcrumb-current" aria-current="page">Songs</span></nav><section class="essentials-heading songs-heading"><div><span class="eyebrow">THE PREMIUM CUTS ARCHIVE</span><h1>Premium Cuts<br><i id="catalog-heading-name">Songs</i></h1><p class="song-lead" id="catalog-heading-lead">Premium Cutsすべての曲を、<em>ひとつの棚に。</em></p><p id="catalog-heading-description">ジャズ、ブラジル、フレンチ・ポップ。<br>こちらの世界もとてもひろかった。</p></div></section><form class="filters" role="search" onsubmit="return false"><label class="search-field"><span aria-hidden="true">⌕</span><input id="search" type="search" aria-label="曲名・アーティストを検索" placeholder="曲名・アーティストを検索"></label><select id="feature-filter" aria-label="特集"><option value="">すべての曲</option><option value="essentials">Premium Cuts Essentials</option><option value="remix">Remix</option></select><select id="series-filter" aria-label="シリーズ"><option value="">すべてのシリーズ</option><option value="tape">MIX TAPE</option><option value="cd">MIX CD</option></select><select id="volume-filter" aria-label="収録作品"><option value="">すべての作品</option>'''+''.join(f'<option value="{v["id"]}">{v["display_code"]} {v["title"]}</option>' for v in volumes)+'''</select><select id="side-filter" aria-label="収録面・ディスク"><option value="">すべての面・ディスク</option><option value="A">Side A</option><option value="B">Side B</option><option value="D1">Disc 1</option><option value="D2">Disc 2</option></select><select id="sort" aria-label="並べ替え"><option value="order">作品・曲順</option><option value="title">曲名 A–Z</option><option value="artist">アーティスト A–Z</option></select><button class="reset" type="button" id="reset">条件をクリア</button></form><div class="list-caption"><span id="result-count" aria-live="polite">'''+str(N)+''' 曲目</span><span>曲名 / アーティスト / 収録作品</span></div><ol class="catalog-list" id="catalog-list">'''+''.join(f'<li class="catalog-row"><a class="catalog-title" href="/tracks/{t["id"]}.html"><strong>{e(t["title"])}</strong><span>{e(t["artist"])}</span><small class="mix-marker">{e(t.get("mix_marker",""))}</small></a><div class="catalog-meta">{feature_badges(t)}<a class="volume-tag" href="/volumes/{t["volume"]}.html">{next(v["display_code"] for v in volumes if v["id"]==t["volume"])} / {position_label(t)}</a></div><a class="row-arrow" href="/tracks/{t["id"]}.html" aria-label="{e(t["title"])}の詳細">↗</a></li>' for t in tracks)+'''</ol><div class="no-results" id="no-results" hidden><span><svg class="asterisk-icon" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><path d="M32 3v58M3 32h58M11.5 11.5l41 41M11.5 52.5l41-41" fill="none" stroke="currentColor" stroke-width="3"/></svg></span><h2>該当する曲が見つかりませんでした。</h2><p>別の綴りで検索するか、条件をクリアしてみてください。</p></div><p class="list-note">同じ曲が複数の作品に収録されている場合は、作品ごとに表示します。</p></main>'''+footer()+'</body></html>';(D/'tracks.html').write_text(page)

profile = json.loads((P/'about_profile.json').read_text())
about_profile = f'<section class="about-profile" aria-labelledby="about-profile-title"><div><span class="eyebrow">{e(profile["eyebrow"])}</span><h2 id="about-profile-title">{e(profile["name"])}</h2><p class="about-profile-byline">{e(profile["byline"])}</p></div><div class="about-profile-copy"><h3>{e(profile["heading"])}</h3><p>{e(profile["lead"])}</p><ul class="profile-links">'+''.join(f'<li><a class="text-link" href="{e(link["url"])}" target="_blank" rel="noopener noreferrer">{e(link["label"])} ↗</a></li>' for link in profile['links'])+'</ul></div></section>'


poster_gallery = f'<section class="about-gallery" aria-labelledby="about-gallery-title"><div class="about-gallery-heading"><div><span class="eyebrow">NOTRE GALERIE · {len(about_posters)} PIÈCES</span><h2 id="about-gallery-title">SUI’S PARENTS</h2><p class="about-gallery-names">NAOYA &amp; SAYA</p></div></div><div class="about-poster-grid">'
for display_number, (number, caption, alt) in enumerate(about_posters, 1):
 with Image.open(P/f'src/assets/about-poster-{number}.webp') as poster_image:
  poster_width, poster_height = poster_image.size
 poster_hash = hashlib.sha256((P/f'src/assets/about-poster-{number}.webp').read_bytes()).hexdigest()[:12]
 poster_gallery += f'<figure class="about-poster"><a href="/assets/about-poster-{number}.webp?v={poster_hash}" target="_blank" rel="noopener noreferrer" aria-label="{display_number:02} / {e(caption)}のポスターを大きく開く（新しいタブ）"><img src="/assets/about-poster-{number}.webp?v={poster_hash}" alt="{e(alt)}" width="{poster_width}" height="{poster_height}" loading="lazy" decoding="async"></a><figcaption><span>{display_number:02} / {e(caption)}</span><span aria-hidden="true">↗</span></figcaption></figure>'
poster_gallery += '</div></section>'
# Temporarily comment out the complete gallery; remove this wrapper to restore it.
poster_gallery = '<!-- ABOUT GALLERY PAUSED\n' + poster_gallery + '\nEND ABOUT GALLERY PAUSED -->'
page=head('このサイトについて | Premium Cuts Listed','Premium Cuts ListedのPremium Cutsの音楽と収録作品について。','/about.html')+'<body id="top">'+header('about')+'''<main id="main" class="wrap about-page"><div class="eyebrow">À PROPOS DE CETTE COLLECTION</div><h1>もう一度、聴きたくて。</h1><div class="about-body"><section><h2>Premium Cutsの収録曲を、たどる。</h2><p>Premium Cuts Listedは、Masanori Suzuki（鈴木雅尭）による「Premium Cuts」に収録された楽曲を紹介する、個人制作のアーカイブです。カセット7作品とMIX CD 15タイトルを、作品別・Side別・ディスク別の曲順で紹介しています。同じ番号でもカセットとMIX CDは別作品として掲載します。</p><p>サイトの構成は、<a class="text-link" href="https://djnaoyaman.github.io/suburbia-classica/" target="_blank" rel="noopener noreferrer">SUBURBIA CLASSICA ↗</a> と <a class="text-link" href="https://djnaoyaman.github.io/cratediggin/" target="_blank" rel="noopener noreferrer">CRATE DIGGIN’ ↗</a> の仕様を引き継いでいます。掲載対象を決めるのはPremium Cutsのトラックリストです。</p></section><section><h2>曲順と、短い合図も大切に。</h2><p>各作品のSide AとSide Bを、収録順にたどれます。intro、jingle、commercial、intermissionなどは曲間の区切りとして記載し、名前のある曲目の件数には含めていません。</p></section><section><h2>一曲の背景を、深く知る。</h2><p>制作年と発売年、アーティストの活動国と録音地、原曲とカバー。それぞれの違いを大切にしながら、音楽の背景を紹介します。</p></section><section><h2>一曲ずつ、育てる。</h2><p>まずは作品と曲の入口をつくりました。曲の背景、国やジャンルとのつながり、関連アーティスト、音源・動画は、資料を確かめながら少しずつ加えていきます。詳しい解説が加わっても、作品ごとの曲順からたどる入り口はそのままです。</p></section><section><h2>デザインについて。</h2><p>ブルーとクリーム色、紙の質感、リズムのある幾何学模様。<br>大好きなフランスの音楽誌や小さなレコード店を思わせる棚のイメージの再現を目指しました。</p></section></div>'''+about_profile+poster_gallery+'''<div class="about-gallery-return"><a class="round-link" href="/#collection">作品の棚へ戻る <span>↗</span></a></div></main>'''+footer()+'</body></html>';(D/'about.html').write_text(page)
# Shared PLAYER page; the playback instance remains outside the replaced main content.
playable_volumes=[v for v in volumes if any(t['volume']==v['id'] and t['id'] in players for t in tracks)]
options='<option value="reference" hidden>参考音源（単独再生）</option><option value="essentials">Essentials</option><option value="all">Songs</option><option value="myspin">Spinout</option><option value="feature:one-note-samba">One Note Samba (10 versions)</option>'+''.join(f'<option value="volume:{v["id"]}">{e(v["display_code"])} {e(v["title"])}</option>' for v in playable_volumes)
page=head('PLAYER | Premium Cuts Listed','Premium Cutsの収録曲を作品の曲順で連続再生。音楽を聴きながら解説やトラックリストを読む。','/player.html')+'<body id="top">'+header('player')+'<main id="main" class="wrap pc-player-page"><span class="eyebrow">THE LISTENING ROOM</span><h1>Listen.<br><i>Dig a little deeper.</i></h1><p>音楽を聴きながら、レコードの背景へ。<br>指定音源のある曲を、作品ごとの曲順で。</p><button type="button" class="pc-play-button" data-play-all>▶ すべての曲を聴く</button><div class="pc-queue-tools"><label for="pc-scope">再生する曲順</label><select id="pc-scope">'+options+'</select><span id="pc-queue-count"></span><button type="button" id="pc-show-all">すべての音源を表示</button><button type="button" id="pc-refresh">最新の曲を確認</button><span id="pc-catalog-status" role="status" aria-live="polite"></span></div><ol id="pc-queue-list" class="pc-queue-list"></ol><noscript><p>連続再生にはJavaScriptを有効にしてください。各楽曲ページのYouTubeリンクからも聴けます。</p></noscript></main>'+footer()+'</body></html>'
(D/'player.html').write_text(page)
# Curated Essentials membership is explicit and independent of future player additions.
feature_rows=''
for n,t in enumerate(essential_tracks,1):
 v=next(v for v in volumes if v['id']==t['volume'])
 a=articles.get(t['id'],{})
 liner=f'<h3>{e(a.get("catch",t["title"]))}</h3><p>{e(a.get("intro","この一曲の背景を、楽曲ページでたどる。"))}</p>'
 feature_rows+=f'<li class="essential-cut"><details class="essential-recording" name="essential-recording"><summary><span class="essential-number">{n:02}</span><span class="essential-song"><strong>{e(t["title"])}</strong><span>{e(t["artist"])}</span></span><span class="essential-open" aria-hidden="true">＋</span></summary><div class="essential-inside"><p class="essential-listening-state">NOW PLAYING</p><div class="essential-actions"><button type="button" class="pc-inline-play" data-play-id="{t["id"]}" data-play-scope="essentials" aria-label="{e(t["title"])}を再生">▶ Listen!!!</button><a class="essential-origin" href="/volumes/{t["volume"]}.html">{e(v["display_code"])} · {location_label(t)} ↗</a></div><details class="essential-liner"><summary>ライナーノーツを開く</summary><div>{liner}<a class="text-link" href="/tracks/{t["id"]}.html">解説と出典を読む ↗</a></div></details></div></details></li>'
page=head('Premium Cuts Essentials | Premium Cuts Listed',essentials['description'],'/features/essentials.html')+'<body id="top">'+header('essentials')+f'<main id="main" class="wrap essentials-page"><div class="breadcrumb"><a href="/">HOME</a> / FEATURE 01</div><section class="essentials-heading"><div><span class="eyebrow">SELECTED BY DJ NAOYAMAN / {essential_count} RECORDINGS</span><h1>Premium Cuts<br><i>Essentials.</i></h1><p class="song-lead">はじめの一曲に、<br>このセレクションを。</p><p>DJ Naoyamanが選び抜いた、Premium Cutsの決定版。<br>ジャズ、ブラジル、フレンチ・ポップ。<br>まずはここから、その奥に広がる音楽へ。</p></div><div class="essentials-summary"><span>THE HEART OF THE COLLECTION</span></div></section><div class="list-caption"><span>{essential_count} ESSENTIAL RECORDINGS</span><span>作品・曲順で掲載</span></div><ol class="essential-list">{feature_rows}</ol><p class="list-note">同じ録音の重複収録はひとつにまとめています。</p><p><a class="text-link" href="/tracks.html?feature=essentials">全曲一覧でEssentialsを絞り込む ↗</a></p></main>'+footer()+'</body></html>'
(D/'features/essentials.html').write_text(page)

from spinout_features import render_one_note_samba
spinout_features_markup=render_one_note_samba(D,one_note_feature,myspin,head,header,footer)

# Spinout stays outside the source archive and Essentials, including its detail pages.
myspin_rows=''
for n,t in enumerate(myspin,1):
 myspin_rows+=f'<li class="essential-cut"><span class="essential-number">{n:02}</span><div><a class="essential-song" href="/tracks/{t["id"]}.html"><strong>{e(t["title"])}</strong><span>{e(t["artist"])}</span></a><span class="essential-origin">{e(t["album"])} · {t["year"]}{("（"+e(t["year_label"])+"）") if t.get("year_label") else ""}</span></div><button type="button" class="pc-inline-play" data-play-id="{t["id"]}" data-play-scope="myspin" aria-label="{e(t["title"])}を再生">▶</button><a class="text-link" href="/tracks/{t["id"]}.html">詳細 ↗</a></li>'
 detail=head(t['title']+' — '+t['artist']+' | Spinout',t['note'],'/tracks/'+t['id']+'.html')+'<body id="top">'+header('myspin')+f'<main id="main" class="wrap song-page"><div class="breadcrumb"><a href="/my-spin.html">Spinout</a> / {n:02}</div><section class="song-hero"><div><span class="eyebrow">SPINOUT / {n:02}</span><h1>{e(t["title"])}</h1><p class="artist-link">{e(t["artist"])}</p></div></section><section id="listen" class="song-editorial pc-listen-card"><div><span class="eyebrow">LISTEN!!!</span><h2>この曲を聴く</h2><p>Spinoutの独立した曲順で再生します。</p></div><div><button type="button" class="pc-play-button" data-play-id="{t["id"]}" data-play-scope="myspin">▶ この曲を聴く</button><p><a class="text-link" href="{e(t["url"])}" target="_blank" rel="noopener noreferrer">YouTubeで開く ↗</a></p></div></section><section class="song-info"><div><span class="eyebrow">RECORDING</span></div><dl><div><dt>アルバム</dt><dd>{e(t["album"])}</dd></div><div><dt>{e(t.get("year_label","発売年"))}</dt><dd>{t["year"]}</dd></div><div><dt>アーティスト</dt><dd>{e(t["artist"])}</dd></div></dl></section><section class="song-editorial"><p>{e(t["note"])}</p><p><a class="text-link" href="{e(t["source"])}" target="_blank" rel="noopener noreferrer">収録情報：{e(t.get("source_label","Apple Music"))} ↗</a></p><p class="research-note">選んだ録音の発売年を優先しています。制作・録音年で補う場合は明記し、再発・配信年とは区別します。</p></section><div class="song-source"><a class="text-link" href="/my-spin.html">Spinoutへ戻る ↗</a></div></main>'+footer()+'</body></html>'
 (D/'tracks'/f'{t["id"]}.html').write_text(detail)
page=head('Spinout | Premium Cuts Listed','Premium Cutsから広がる、新しい独立したセレクション。','/my-spin.html')+'<body id="top">'+header('myspin')+f'<main id="main" class="wrap essentials-page"><div class="breadcrumb"><a href="/">HOME</a> / SPINOUT</div><section class="essentials-heading"><div><span class="eyebrow">SELECTED BY DJ NAOYAMAN</span><h1>Spinout.</h1><p class="song-lead">ここから、次の一曲へ。</p><p>Premium Cutsから広がる、新しいセレクション。<br>DJ Naoyaman が世界中を巡りコレクト。<br>元の収録曲をたどるSongs、殿堂入りのEssentialsとは分けて楽しむリストです。</p></div></section><div class="list-caption"><span>{len(myspin)} RECORDINGS</span><span>選曲順</span></div><ol class="essential-list">{myspin_rows}</ol>{spinout_features_markup}</main>'+footer()+'</body></html>'
(D/'my-spin.html').write_text(page)

# The all-site directory is a categorized index, never a mixed playback queue.
all_sections=''
for key,label,items in [('songs-tape','Songs · MIX TAPES',[t for t in tracks if t['format']=='tape']),('songs-cd','Songs · MIX CDS',[t for t in tracks if t['format']=='cd'])]:
 rows=''.join(f'<li class="catalog-row"><a class="catalog-title" href="/tracks/{t["id"]}.html"><strong>{e(t["title"])}</strong><span>{e(t["artist"])}</span></a><div class="catalog-meta">{feature_badges(t)}<a class="volume-tag" href="/volumes/{t["volume"]}.html">{e(next(v["display_code"] for v in volumes if v["id"]==t["volume"]))} / {position_label(t)}</a></div></li>' for t in items)
 all_sections+=f'<section id="{key}" class="all-category"><h2>{label} <small>{len(items)} 曲目</small></h2><ol class="catalog-list">{rows}</ol></section>'
all_sections+=f'<section id="my-spin" class="all-category"><h2>Spinout <small>{len(myspin)} 曲目</small></h2><ol class="essential-list">{myspin_rows}</ol></section>'
all_page=head('すべての曲 — Songs & Spinout | Premium Cuts Listed','SongsとSpinoutをカテゴリ別にたどる、サイト全体の楽曲インデックス。','/all-tracks.html')+'<body id="top">'+header('')+f'<main id="main" class="wrap catalog-page"><section class="catalog-heading"><div><span class="eyebrow">INDEX DES MORCEAUX</span><h1>すべての曲を、<br><i>ひとつの棚に。</i></h1></div><p><strong>{N+len(myspin)} 曲目</strong><br>Songs {N} / Spinout {len(myspin)}</p></section><nav class="all-category-nav" aria-label="楽曲カテゴリ"><a class="text-link" href="#songs-tape">Songs · TAPES ↓</a><a class="text-link" href="#songs-cd">Songs · CDS ↓</a><a class="text-link" href="#my-spin">Spinout ↓</a><a class="text-link" href="/features/essentials.html">Essentials ↗</a></nav><p class="list-note">Songsは作品別の掲載数です。EssentialsはSongs内の選曲として表示し、重ねて数えません。再生リストはカテゴリごとに分かれています。</p>'+all_sections+'</main>'+footer()+'</body></html>'
(D/'all-tracks.html').write_text(all_page)

# Each mix has an explicit queue-start action, independent from browsing.
for v in playable_volumes:
 pagefile=D/f'volumes/{v["id"]}.html';markup=pagefile.read_text()
 markup=markup.replace('<div class="pills">',f'<button type="button" class="pc-play-button" data-play-volume="{v["id"]}">▶ この作品の曲順で聴く</button><div class="pills">',1)
 pagefile.write_text(markup)
# Matching sharing and home-screen assets.
(D/'favicon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#f2e8d7"/><circle cx="32" cy="32" r="25" fill="#126887"/><circle cx="32" cy="32" r="10" fill="#f2e8d7"/><circle cx="32" cy="32" r="3" fill="#126887"/></svg>')
icon=Image.new('RGB',(180,180),'#f2e8d7');dr=ImageDraw.Draw(icon);dr.ellipse((15,15,165,165),fill='#126887');dr.ellipse((60,60,120,120),fill='#f2e8d7');dr.ellipse((82,82,98,98),fill='#126887');icon.save(D/'apple-touch-icon.png')
urls=['/','/update/','/all-tracks.html','/my-spin.html','/features/essentials.html','/features/one-note-samba.html','/tracks.html','/about.html','/player.html']+['/volumes/'+v['id']+'.html' for v in volumes]+['/tracks/'+t['id']+'.html' for t in tracks+myspin]
# MINA: generated from the exact canonical public sitemap, not URL/user input.
mina_routes = {base_path+u: {
 'content_group': 'song' if u.startswith('/tracks/') else 'volume' if u.startswith('/volumes/') else 'feature' if u.startswith('/features/') else 'home' if u=='/' else 'collection',
 'content_id': u.strip('/').removesuffix('.html').replace('/','_') or 'index'
 } for u in urls}
(D/'mina-routes.js').write_text('window.PremiumMINARoutes = '+json.dumps(mina_routes,ensure_ascii=True,separators=(',',':'))+';\n')
(D/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+origin+u+'</loc><lastmod>'+SOURCE_MODIFIED+'</lastmod></url>' for u in urls)+'</urlset>');(D/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+origin+'/sitemap.xml\n')
print(json.dumps({'volumes':len(volumes),'entries':len(tracks),'corrected':sum(t['status']=='corrected' for t in tracks),'pending':sum(t['status']=='pending' for t in tracks),'counts':[(v['id'],v['count']) for v in volumes]},ensure_ascii=False))

# Project Pages lives below /premiumcuts rather than the domain root.
if base_path:
 for page in D.rglob('*.html'):
  markup=page.read_text()
  for attr in ['href','src']:
   markup=markup.replace(attr+'="/',attr+'="'+base_path+'/')
  page.write_text(markup)
 js=(D/'app.js').read_text().replace('href="/tracks/','href="'+base_path+'/tracks/').replace('href="/volumes/','href="'+base_path+'/volumes/').replace('href="/features/','href="'+base_path+'/features/')
 (D/'app.js').write_text(js)
(D/'.nojekyll').write_text('')

# Metadata stays separate from catalog content and playback behavior.
from share_metadata import enrich
enrich(D,origin,base_path,SOURCE_MODIFIED)
