"""Count TLS 1.3 application records in memory after a local handshake."""
import ssl
import subprocess
import tempfile


def measure():
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(['openssl','req','-newkey','rsa:2048','-nodes','-x509',
                        '-days','1','-subj','/CN=localhost','-keyout','key.pem',
                        '-out','cert.pem'], cwd=folder, check=True, stderr=subprocess.PIPE)
        server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server.load_cert_chain(folder+'/cert.pem',folder+'/key.pem')
        client = ssl.create_default_context(cafile=folder+'/cert.pem')
        client.minimum_version = ssl.TLSVersion.TLSv1_3
        ci,co,si,so = [ssl.MemoryBIO() for _ in range(4)]
        a = client.wrap_bio(ci,co,server_hostname='localhost')
        b = server.wrap_bio(si,so,server_side=True)
        for _ in range(10):
            for peer,out,target in [(a,co,si),(b,so,ci)]:
                try:
                    peer.do_handshake()
                except ssl.SSLWantReadError:
                    pass
                if out.pending:
                    target.write(out.read())
            if a.version() and b.version():
                break
        assert a.version() == b.version() == 'TLSv1.3'
        for size in [88,160]:
            for copies in [1,2]:
                total = 0
                for _ in range(copies):
                    a.write(bytes(size))
                    data = co.read()
                    total += len(data)
                    si.write(data)
                    assert b.read(size) == bytes(size)
                print(size,copies,total)


if __name__ == '__main__':
    measure()
