# coding: utf-8
# -*- mode: ruby -*-
# vi: set ft=ruby :

# Vagrantfile API/syntax version.
VAGRANTFILE_API_VERSION = "2"
Vagrant.require_version ">=1.7.0"

$bootstrap_ubuntu = <<SCRIPT
set -o errexit
export DEBIAN_FRONTEND=noninteractive
# apt-get update && sudo apt-get -y upgrade && sudo apt-get -y dist-upgrade
apt-get update
# The native Python 3 is recent enough
apt-get install -y python3-venv python3-pip
SCRIPT

$install_mosquitto = <<SCRIPT
set -o errexit
export DEBIAN_FRONTEND=noninteractive
apt-get install -y mosquitto mosquitto-clients

cat <<EOT > /etc/mosquitto/conf.d/localbroker.conf
allow_anonymous true
listener 1883 192.168.123.123
EOT

systemctl enable mosquitto
systemctl restart mosquitto
systemctl status --full --no-pager mosquitto
SCRIPT

$install_mqtt2msg = <<SCRIPT
set -o errexit
rm -rf /vagrant/env
/vagrant/mqtt2msg/bin/create-env.sh
source /vagrant/env/bin/activate
pip install --upgrade pip
grep -qF '/vagrant/env/bin/activate' ~/.bashrc || \
    echo '[ -e /vagrant/env/bin/activate ] && source /vagrant/env/bin/activate' >> ~/.bashrc

ln -sfn /vagrant/data/config.yaml.vagrant ~/mqtt2msg.config.yaml
sudo cp -v /vagrant/mqtt2msg/bin/mqtt2msg.service.vagrant /lib/systemd/system/mqtt2msg.service
sudo systemctl enable --now mqtt2msg.service

ln -sfn /vagrant/mqtt2msg/bin/tail_log.sh ~/tail_log.sh
ln -sfn /vagrant/mqtt2msg/bin/reload_config.sh ~/reload_config.sh
ln -sfn /vagrant/mqtt2msg/tests/basic_test.sh.vagrant ~/basic_test.sh
SCRIPT

$test_mqtt2msg = <<SCRIPT
set -o errexit
sudo systemctl status --full --no-pager mqtt2msg
sleep 5  ; # give it a few secs for service to start
~/basic_test.sh
SCRIPT


Vagrant.configure(2) do |config|

    vm_memory = ENV['VM_MEMORY'] || '512'
    vm_cpus = ENV['VM_CPUS'] || '2'

    config.vm.hostname = "mqtt2msgVM"
    config.vm.box = "cloud-image/ubuntu-24.04"
    config.vm.box_check_update = false

    # config.vm.synced_folder "#{ENV['PWD']}", "/vagrant", sshfs_opts_append: "-o nonempty", disabled: false, type: "sshfs"
    # Optional: Uncomment line above and comment out the line below if you have
    # the vagrant sshfs plugin and would like to mount the directory using sshfs.
    # env is created inside the VM. Without the exclude, rsync --delete wipes
    # it on every "vagrant up" or "vagrant reload" and the service can't start.
    config.vm.synced_folder ".", "/vagrant", type: "rsync", rsync__exclude: ["env/"]

    config.vm.network 'private_network', ip: "192.168.123.123"

    config.vm.provision "bootstrap_ubuntu", type: "shell", inline: $bootstrap_ubuntu
    config.vm.provision "install_mosquitto", type: "shell", inline: $install_mosquitto
    config.vm.provision "install_mqtt2msg", type: "shell", inline: $install_mqtt2msg, privileged: false
    config.vm.provision "test_mqtt2msg", type: "shell", inline: $test_mqtt2msg, privileged: false

    config.vm.provider 'libvirt' do |lb|
        lb.nested = true
        lb.memory = vm_memory
        lb.cpus = vm_cpus
        lb.suspend_mode = 'managedsave'
        #lb.storage_pool_name = 'images'
    end
    config.vm.provider "virtualbox" do |vb|
       vb.memory = vm_memory
       vb.cpus = vm_cpus
       vb.customize ["modifyvm", :id, "--nested-hw-virt", "on"]
       vb.customize ["modifyvm", :id, "--nictype1", "virtio"]
       vb.customize [
           "guestproperty", "set", :id,
           "/VirtualBox/GuestAdd/VBoxService/--timesync-set-threshold", 10000
          ]
    end
end
