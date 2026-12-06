"""CDP/1.0 ingress. No server, execution, authentication provider or core writes.

The host supplies authenticated identity, destination and current authorization.
Message data never supplies those trusted values. Accepted messages remain advisory.
"""
import copy
import hashlib
import hmac
import json
from datetime import datetime
from uuid import UUID


class BoundaryRejected(ValueError):
    pass


def _reject(message):
    raise BoundaryRejected(message)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _reject('Duplicate JSON key')
        result[key] = value
    return result


def receive(raw, *, authenticated_sender, local_recipient, authorize, allowed_types,
            max_bytes=1048576):
    """Validate bytes, identity binding and current permission; return detached data.

    authorize receives (sender, recipient, message_type, detached envelope).
    It must return the bool True, and verify purpose, rights and replay/freshness
    according to host policy. This function does not certify that provider.
    """
    if not isinstance(raw, bytes) or len(raw) > max_bytes:
        _reject('Invalid or oversized input')
    if not callable(authorize):
        _reject('Authorization provider required')
    for value in (authenticated_sender, local_recipient):
        if not isinstance(value, str) or not value.strip():
            _reject('Trusted host identity required')
    try:
        envelope = json.loads(raw.decode('utf-8'), object_pairs_hook=_pairs,
                              parse_constant=lambda _: _reject('Nonfinite number'))
        required = {'message_type','sender','recipient','payload','authority','protocol','id','ts','sha256'}
        if not isinstance(envelope, dict) or set(envelope) != required:
            _reject('Envelope fields differ from CDP V7')
        if envelope['protocol'] != 'CDP/1.0':
            _reject('Unsupported protocol')
        if not isinstance(envelope['message_type'], str) or envelope['message_type'] not in allowed_types:
            _reject('Unsupported message type')
        if envelope['authority'] not in ('NONE','ADVISORY','SHADOW_REQUEST'):
            _reject('Production authority prohibited')
        if envelope['sender'] != authenticated_sender or envelope['recipient'] != local_recipient:
            _reject('Identity or destination mismatch')
        if not isinstance(envelope['payload'], dict):
            _reject('Object payload required')
        UUID(envelope['id'])
        if datetime.fromisoformat(envelope['ts']).tzinfo is None:
            _reject('Timestamp timezone required')
        body = {key:value for key,value in envelope.items() if key != 'sha256'}
        encoded = json.dumps(body, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':'), allow_nan=False).encode('utf-8')
        digest = hashlib.sha256(encoded).hexdigest()
        if not isinstance(envelope['sha256'], str) or not hmac.compare_digest(digest, envelope['sha256']):
            _reject('Body integrity mismatch')
        # A callback cannot mutate the returned envelope by retaining its argument.
        if authorize(authenticated_sender, local_recipient, envelope['message_type'], copy.deepcopy(envelope)) is not True:
            _reject('Current permission denied')
        return copy.deepcopy(envelope)
    except BoundaryRejected:
        raise
    except Exception as error:
        raise BoundaryRejected('Invalid message or authorization failure') from error
