#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate wall-clock meeting windows against local/peer IANA clocks."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parents[1]
PEERS={'tokyo':'Asia/Tokyo','dubai':'Asia/Dubai','london':'Europe/London'}
def check_offsets():
    checked=0
    for delta in range(-720,720,15):
        start=max(480,480-delta);end=min(1200,1200-delta)
        live=[480<=m<1200 and 480<=(m+delta)%1440<1200 for m in range(1440)]
        assert live==[start<=m<end for m in range(1440)]
        checked+=len(live)
    print('Wall-clock window fixtures:',checked)
def emit():
    contract=E.Element('WffContract',version='1')
    for i,(home,peer,day,minute) in enumerate((
        (h,p,d,m) for h,p in [('Asia/Almaty','tokyo'),('UTC','dubai'),('Asia/Kolkata','london'),('America/New_York','tokyo'),('Pacific/Auckland','london'),('Asia/Kathmandu','dubai'),('Europe/London','tokyo'),('Asia/Tokyo','tokyo')] for d in ['2026-03-29','2026-12-29'] for m in [0,480,609,1199,1439])):
        y,mo,da=map(int,day.split('-'));t=datetime(y,mo,da,minute//60,minute%60,tzinfo=ZoneInfo(home));other=t.astimezone(ZoneInfo(PEERS[peer]))
        delta=(int((other.utcoffset()-t.utcoffset()).total_seconds()//60)+720)%1440-720
        start=max(480,480-delta);end=min(1200,1200-delta);known=int(start<end);active=int(start<=minute<end);left=0 if not known else end-minute if active else start-minute if minute<start else 1440-minute+start
        ambient=i%2==1
        s=E.SubElement(contract,'Scenario',id=f'zone-{i}',mode='AMBIENT' if ambient else 'ACTIVE',date=day,time=t.strftime('%H:%M:%S'),zone=home)
        E.SubElement(s,'Set',name='CONFIGURATION.city',type='string',value=peer)
        for n,v in [('homeHour',t.hour),('homeMinute',t.minute),('peerHour',other.hour),('peerMinute',other.minute),('offset',delta),('openStart',start),('openEnd',end),('known',known),('isOpen',active),('left',left)]:
            E.SubElement(s,'Reference',name=n,equals=str(v),epsilon='0.0001')
        E.SubElement(s,'Visible',select="//Group[@name='Ambient']",count=str(int(ambient)))
        E.SubElement(s,'Visible',select="//Group[@name='Active']",count=str(int(not ambient)))
        E.SubElement(s,'Visible',select="//PartImage[@name='PhoneIcon']",count=str(known))
    E.indent(contract);E.ElementTree(contract).write(ROOT/'source/verity-contract.xml',encoding='utf-8',xml_declaration=True)
    print(len(contract),'native scenarios')
if __name__=='__main__':check_offsets();emit()
