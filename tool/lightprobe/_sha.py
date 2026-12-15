import hashlib,io
p=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_sample\r552_sample_demo.vmf"
print(hashlib.sha256(open(p,'rb').read()).hexdigest())
