from __future__ import annotations
from milk_ai.mais_territorial_sensor_fabric_v8 import TerritorialSensorFabric

def deliberate(required_domains, available_domains):
    req=set(required_domains); have=set(available_domains)
    missing=sorted(req-have)
    fabric=TerritorialSensorFabric()
    plan=fabric.plan(req)
    return {
      'decision':'ACCEPT_FOR_SHADOW' if not missing and plan['decision']=='PLAN_READY' else 'REQUEST_REVIEW',
      'missing_domains':missing,
      'source_plan':plan['source_plan'],
      'milk_statement':(
        'A cobertura territorial requerida está presente para este shadow.'
        if not missing else
        'O manifesto exige proteção territorial aqui e eu não tenho sensor suficiente.'
      ),
      'production_authority':False
    }
