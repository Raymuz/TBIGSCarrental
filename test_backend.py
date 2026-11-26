import unittest
from backend import create_app
class Tests(unittest.TestCase):
    def setUp(self):
        self.token='x'*40; self.headers={'Authorization':'Bearer '+self.token}
        self.c=create_app(lambda m,h:'reply: '+m,lambda:{'vehicles':[]},self.token).test_client()
    def test_health(self): self.assertEqual(self.c.get('/health').status_code,200)
    def test_auth(self): self.assertEqual(self.c.get('/api/v1/fleet').status_code,401)
    def test_fleet(self): self.assertEqual(self.c.get('/api/v1/fleet',headers=self.headers).json,{'vehicles':[]})
    def test_chat(self): self.assertEqual(self.c.post('/api/v1/chat',headers=self.headers,json={'message':'hello'}).json,{'reply':'reply: hello'})
    def test_invalid(self): self.assertEqual(self.c.post('/api/v1/chat',headers=self.headers,json={'message':'hello','history':[{'role':'system','content':'bad'}]}).status_code,400)
    def test_no_write(self): self.assertEqual(self.c.post('/api/v1/reservations',headers=self.headers,json={}).status_code,404)
    def test_bad_json(self): self.assertEqual(self.c.post('/api/v1/chat',headers=self.headers,json=[]).status_code,400)
    def test_no_store(self): self.assertEqual(self.c.get('/health').headers['Cache-Control'],'no-store')
if __name__=='__main__': unittest.main()
