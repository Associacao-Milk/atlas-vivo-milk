"""Reauthorize each execution using the existing native fabric and executor."""
class ReauthorizingExecutor:
    def __init__(self, executor, fabric):
        self.executor=executor
        self.fabric=fabric

    def propose(self, action_type, payload=None, *, reason=None):
        return self.executor.propose(action_type, payload or {}, reason=reason)

    def approve_and_execute(self, proposal_id, approval_code):
        proposal=self.executor._verify(proposal_id, approval_code)
        self.fabric.require_execution_context(proposal)
        self.fabric.require_proposal_allowed(proposal['action_type'], proposal.get('payload') or {})
        return self.executor.approve_and_execute(proposal_id, approval_code)
