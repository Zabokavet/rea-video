"""Shot plan. (first segment, last segment, [visuals]). Visual: (kind, name, options)
kind v=stock clip, p=photo, g=graphic. options: w=weight, at=clip start, cap=caption, tag=headline words shown when spoken."""
V=lambda n,**o:('v',n,o); P=lambda n,**o:('p',n,o); G=lambda n,**o:('g',n,o)
PLAN=[
 # 1 HOOK
 (0,0,[G('intro',w=1.0),G('compare',w=1.5,cue=['200','pandan'])]),
 (1,1,[P('undg',cap='Université Notre-Dame, Petit-Goâve, Ayiti'),P('uasd_tower',cap='UASD, Santo Domingo, RD'),V('ht4',cap='Ayiti')]),
 (2,2,[V('eng_plan'),V('scaffold'),G('two')]),
 (3,3,[V('study1')]),
 (4,4,[V('empty1',tag=[('kantite','KANTITE?')]),V('micro2',tag=[('kalite','KALITE?')])]),
 (5,5,[V('library1')]),
 # 2 INTRO
 (6,6,[V('ht3',cap='Ayiti')]),
 (7,7,[G('two')]),
 (8,8,[V('campus1'),V('group2',at=2)]),
 (9,9,[V('notes',tag=[('edikasyon,','EDIKASYON')]),V('eng_floorplan',tag=[('pwofesyonèl,','FÒMASYON PWOFESYONÈL')]),V('lect1',tag=[('inivèsitè','SISTÈM INIVÈSITÈ')]),V('grad2',tag=[('diplome','PLAS DIPLOME YO')])]),
 (10,10,[V('library2')]),
 (11,11,[V('lect2'),P('lib_tardieu',cap='Bibliothèque Michèle Tardieu, Petyonvil, Ayiti')]),
 # 3 HAITI NUMBERS
 (12,12,[V('files1'),G('regions'),V('files2')]),
 (13,15,[G('stat_ht',cue=['199','23','10','158','8'])]),
 # 4 DOMINICAN REPUBLIC
 (16,16,[V('sd2',cap='Santo Domingo, RD'),P('uasd_lib',cap='Bibliyotèk Pedro Mir, UASD, Santo Domingo'),P('pucmm_lib',cap='Bibliyotèk Universidad Católica Santo Domingo')]),
 (17,17,[G('stat_dr',cue=['57','14','43'])]),
 (18,19,[G('not199',cue=['pa','plizyè'])]),
 # 5 WHY CROSS
 (20,20,[P('lib_com',cap='Bibliyotèk kominotè Vialet, Ayiti'),V('ht2',cap='Ayiti')]),
 (21,21,[G('route')]),
 (22,22,[V('money'),V('suit2'),V('bus1')]),
 # 6 QUALITY AND EQUIPMENT
 (23,23,[V('micro1',tag=[('laboratwa?','LABORATWA?')]),V('med1',tag=[('ekipman?','EKIPMAN?')]),V('meet2',tag=[('estaj?','ESTAJ?')])]),
 (24,24,[V('prof3',tag=[('disiplin','DISIPLIN AKADEMIK?')]),V('shake1',tag=[('travay','TRAVAY?')])]),
 (25,25,[P('class_ht',cap='Yon sal klas ann Ayiti'),V('study2')]),
 (26,26,[V('study1',at=9)]),
 (27,27,[V('files2',at=9)]),
 (28,28,[V('prof2',tag=[('kalite','KALITE FÒMASYON')]),V('prof1',tag=[('pwofesè','KALIFIKASYON PWOFESÈ')]),V('micro3',tag=[('ekipman','EKIPMAN')])]),
 (29,29,[V('diploma'),V('shake2')]),
 # 7 WORK AND ENGINEERS
 (30,30,[V('crane2')]),
 (31,31,[V('crane1',tag=[('konstriksyon,','KONSTRIKSYON')]),V('eng_plan',at=6,tag=[('jeni','JENI SIVIL')]),V('bridge1',tag=[('enfrastrikti,','ENFRASTRIKTI')]),V('laptop1',tag=[('teknoloji','TEKNOLOJI')])]),
 (32,32,[V('meet1',title='KI KOTE PWOFESYONÈL YO YE?'),V('scaffold',at=3,title='KI KOTE PWOFESYONÈL YO YE?')]),
 (33,33,[V('data2'),V('eng_woman')]),
 (34,34,[V('asphalt'),V('meet2',at=2)]),
 (35,35,[V('exam1',tag=[('konpetans?','KONPETANS?')]),V('diploma',at=8,tag=[('Rekonesans','REKONESANS DIPLÒM?')]),V('meet3',tag=[('Eksperyans','EKSPERYANS?')])]),
 (36,36,[V('shake1',at=10,tag=[('Rezo','REZO TRAVAY?')]),V('group3')]),
 (37,37,[V('study3'),V('phone2')]),
 (38,38,[V('grad1')]),
 (39,39,[V('biz1',tag=[('travay','ANTRE NAN MACHE TRAVAY')]),V('eng_floorplan',at=12,tag=[('dirije','DIRIJE PWOJÈ')]),V('biz2',tag=[('kreye','KREYE ANTREPRIZ')]),V('ht1',cap='Ayiti',tag=[('devlopman','DEVLOPE PEYI A')])]),
 # 8 IQ
 (40,40,[V('phone1'),V('exam2')]),
 (41,41,[V('data1',title='IQ: ÈSKE CHIF YO FYAB?'),V('phone1',at=14,title='IQ: ÈSKE CHIF YO FYAB?')]),
 (42,44,[G('iq',cue=['metòd','echantiyon','kondisyon'])]),
 (45,45,[V('files1',at=1),V('data1',at=12)]),
 (46,46,[V('campus1',at=4),V('group1')]),
 (47,47,[V('study2',at=12)]),
 (48,48,[V('library1',at=14)]),
 (49,49,[V('notes',at=8),V('lab1')]),
 # 9 THE BIG QUESTION
 (50,50,[G('qq',cue=['mank'])]),
 (51,51,[V('empty2',at=1,tag=[('laboratwa,','MANK LABORATWA?')]),V('money',at=8,tag=[('finansman,','MANK FINANSMAN?')]),V('micro2',at=6,tag=[('rechèch','MANK RECHÈCH?')])]),
 (52,52,[V('prof3',at=8,tag=[('pwofesè','MANK ANKADREMAN?')]),V('med2',tag=[('estaj','MANK ESTAJ?')]),P('lib_fic',cap='Bibliothèque Haïtienne F.I.C., Pòtoprens',tag=[('estabilite','MANK ESTABILITE?')])]),
 (53,53,[V('lect1',at=2),V('crane2',at=20,tag=[('koneksyon','MANK KONEKSYON?')])]),
 (54,54,[P('uasd_garden',cap='UASD, Santo Domingo, RD'),V('ht4',at=3,cap='Ayiti')]),
 (55,56,[G('chain',cue=['konesans','konpetans,','inovasyon,','travay'])]),
 # 10 CONCLUSION
 (57,57,[V('cap2',cap='Okap, Ayiti')]),
 (58,58,[V('study3',at=12),V('prof2',at=4),V('group3',at=8)]),
 (59,59,[P('lib_old',cap='Bibliyotèk Haitian-American Institute, Pòtoprens (foto achiv)')]),
 (60,60,[V('micro3',at=9),V('eng_woman',at=7)]),
 (61,61,[V('phone2',at=4)]),
 (62,63,[G('final',cue=['Ayiti','oswa'])]),
 (64,64,[G('two'),V('sd1',cap='Santo Domingo, RD'),V('ht3',at=3,cap='Ayiti')]),
 (65,65,[V('group2',at=5),V('phone1',at=20)]),
 (66,66,[G('outro')]),
]
