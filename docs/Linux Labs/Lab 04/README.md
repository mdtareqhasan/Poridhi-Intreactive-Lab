# Managing Sudo Access for System Administration

In a production environment, granting root password access to multiple users poses security risks. Instead, privileged users are given sudo access based on their roles. This lab will guide you through creating users with different levels of sudo privileges and configuring restricted administrative access.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/intro.svg)

## Lab Scenario

You are a system administrator tasked with creating and managing users with different sudo privileges. The company's security policy prohibits sharing the root password and requires role-based access for all administrative tasks.

In this lab, you will set up a proper sudo-based access control system:
- Create an `superadmin` group for users who need full system access
- Set up a `rootuser` user with complete administrative privileges
- Configure a `serviceop` user with limited permissions to manage only specific services
- Verify that each user can only perform their authorized tasks

## What is `sudo` Management?

Sudo management is a technique to restrict and manage privileged access, using sudo configuration files. Administrators can either use a single configuration file (`/etc/sudoers`), or create multiple per-user configuration files inside the `/etc/sudoers.d` directory.

These files define which users can run specific commands as root. They also include settings like whether a password is needed, which computers or networks can use these rules, and where to log failed login attempts.

## What does the `sudo` actually do?

Adding the `sudo` keyword before a command instructs the operating system to execute it as the root user. Here’s how a typical sudo command is run:

- Check the `/etc/sudoers` file and any files in `/etc/sudoers.d` to see what commands the user is allowed to run.  
- If the user doesn't have permission to run the entered command, stop the process. Otherwise, continue.
- If required, ask the user to enter their password.  
- Create a new child process.  
- In that child process, run the command with root privileges.

## Step 1: Creating the `superadmin` Group and Users

First, create the superadmin group:
```bash
sudo groupadd superadmin
```

Run the following commands to create two new users:
```bash
sudo useradd -m serviceop
sudo useradd -G superadmin -m rootuser
```
The `-m` option ensures that a home directory is created for each user. The `-G superadmin` option adds `rootuser` to the `superadmin` group, granting administrative privileges.

### Setting User Passwords

Assign the password to both users:
```bash
sudo passwd serviceop
sudo passwd rootuser
```
Enter and confirm the password when prompted.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/image.png)

## Step 2: Verifying Sudo Permissions

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/rootuser.svg)

Check the `/etc/sudoers` file using `visudo` to ensure that the `superadmin` group has unrestricted sudo access:

```bash
sudo visudo
```

Add the following line to give the `superadmin` group unrestricted sudo access:

```
%superadmin ALL=(ALL) ALL
```
Save and exit the editor.

## Step 3: Testing Administrative Access

### Switching to the `rootuser` User

From the root account, switch to `rootuser`:

```bash
sudo su - rootuser
```

Attempt to read the `/etc/shadow` file:

```bash
cat /etc/shadow
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/image-1.png)

This will be denied. Now, try using `sudo`:

```bash
sudo cat /etc/shadow
```

This should succeed since `rootuser` has been granted sudo access.

After verifying access, exit the `rootuser` account:

```bash
exit
```

## Step 4: Configuring Sudo Access for a Service Operator

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/serviceop.svg)

### Creating a Custom Sudoers File

Create a new `sudoers` file for service operators:

```bash
sudo visudo -f /etc/sudoers.d/serviceop
```

Add the following content:

```
Cmnd_Alias  SERVICE = /bin/systemctl restart sshd.service, /bin/systemctl reload sshd.service
```

Assign `serviceop` permission to use these commands:

```
serviceop ALL=SERVICE
```
Save and exit.

## Step 5: Testing Service Operator Privileges

### Switching to `serviceop`

```bash
sudo su - serviceop
```

### Restarting the SSH Service

```bash
sudo systemctl restart sshd.service
```
This should succeed since `serviceop` has been granted permission to restart the SSH service.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/image-2.png)

### Testing Access Restriction

Try viewing the status of the SSH service:

```bash
sudo systemctl status sshd.service
```

This will be denied, confirming that `serviceop` only has permissions for restarting the SSH service.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/image-3.png)

### Verifying Service Restart

#### Using the Process ID

After restarting the service, verify it actually restarted using this method:

1. Check the process ID of the service:

    ```bash
    pidof sshd
    ```

2. Now, restart the service from the serviceop account:

    ```bash
    sudo systemctl restart sshd.service
    ```

3. Check the process ID of the service again:

    ```bash
    pidof sshd
    ```

We can see that the process ID has changed, confirming that the service has been restarted.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/image-4.png)
    
#### Using the Process Name

Check how long the sshd process has been running:

```bash
ps -eo pid,etime,cmd | grep sshd
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2004/images/image-5.png)

We can see that the process has been running for `00:40`, confirming that the service has been restarted 40 seconds ago.

## What `sudo` Does in This Process

1. **Authentication Gateway**: 
   When users run `sudo`, it prompts for their password (not the root password) and authenticates them as themselves before granting elevated privileges.

2. **Permission Verification**:
   After authentication, sudo checks the `/etc/sudoers` file and `/etc/sudoers.d/` directory to determine if the user is authorized to run the specific command they're attempting.
   
3. **Policy Enforcement**:
   - ***For the rootuser (member of superadmin group):*** sudo verifies the `%superadmin ALL=(ALL) ALL` rule and grants permission to run any command as any user
   - ***For serviceop:*** sudo checks the `serviceop ALL=SERVICE` rule plus the `Cmnd_Alias SERVICE` definition, and only allows the specific commands listed there

4. **Privilege Elevation**:
   If permitted, sudo temporarily elevates the user's privileges just for that specific command, then returns to normal privileges afterward

5. **Logging**:
   Every sudo command attempt (successful or failed) is logged with the username, timestamp, and command, providing accountability

### Example in Action

When serviceop runs:
```bash
sudo systemctl restart sshd.service
```

Here's the exact sequence:
1. Sudo prompts for serviceop's password
2. After authentication, sudo checks `/etc/sudoers.d/serviceop` 
3. It finds that serviceop can run commands in the SERVICE alias
4. It confirms that `systemctl restart sshd.service` is in the SERVICE alias
5. Sudo temporarily grants root-level privileges just for this specific command
6. The command executes with root privileges
7. The action is logged
8. Control returns to serviceop with normal unprivileged access

If serviceop tried to run a different command:

```bash
sudo systemctl status sshd.service
```

Sudo would deny it because this command isn't in the permitted list.

This is how sudo enforces the principle of least privilege - users can only do exactly what they're configured to do, nothing more.

## Conclusion

This lab demonstrated how to create and manage sudo access for different users. By following best practices, system security can be maintained while ensuring administrators have the necessary privileges for their tasks. The principle of least privilege helps minimize risk while still enabling staff to perform their duties effectively.