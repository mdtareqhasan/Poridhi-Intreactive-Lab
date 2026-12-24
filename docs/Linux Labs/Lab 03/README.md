# User Account Management in Linux

User account management is a fundamental aspect of system administration. It ensures that users have the appropriate access and permissions while maintaining security and organization within the system. This documentation provides a step-by-step guide on managing user accounts in a Linux environment.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/user-management.svg)

## Lab Overview

This guide will walk through the process of managing user accounts, including creating new users, assigning passwords, adding users to groups, modifying user details, and deleting users when necessary.

In this lab, you will:
- Create new user accounts
- Set user passwords
- Modify user properties like home directory and default shell
- Add users to groups
- Lock and unlock user accounts
- Delete user accounts

## Part 1: Creating a New User

Let's start by creating a new user account named "joker".

```bash
sudo useradd joker
```

To verify that the user was created, we'll examine the /etc/passwd file:

```bash
sudo grep -w 'joker' /etc/passwd 
```

The `/etc/passwd` file is like a phonebook for user accounts. Each line represents one user account, with different pieces of information separated by colons (:).

You should see output similar to:

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image.png)

This line shows:
- **Username:** joker
- **Password:** x (the actual password is stored securely elsewhere)
- **User ID:** 1000
- **Group ID:** 1000
- **Home Directory:** /home/joker, but it hasn't been created yet
- **Default Shell:** /bin/sh

## Part 2: Creating a User with a Home Directory

Now, let's create another user named `bob` and give them a home directory.

```bash
sudo useradd -m bob 
```

The `-m` option tells the system to create a home directory for the user. A home directory is like a personal folder where a user can store their files and settings.

Let's verify that the home directory was created:

```bash
sudo ls -ld /home/bob 
```

You should see output similar to:

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-1.png)

This output shows:

- `d` at the start means it's a directory
- `rwxr-xr-x` shows who can read, write, or execute in this directory
- The two bob entries show that both the user and group owner of this directory is bob
- 4096 is the size of the directory in bytes
- Mar 07 19:07 is when the directory was created
- `/home/bob` is the location of the directory

## Part 3: Setting a User Password

Now we need to set a password for our new users. Let's set a password for `joker`.

```bash
sudo passwd joker 
```

You'll be asked to enter a new password twice. For this lab, use a simple password like `password123`.

>**Note:** The password will not be displayed as you type it. This is a security feature to prevent others from seeing your password as you type it.

If successful, you'll see a message saying `passwd: password updated successfully`.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-2.png)

>**Note:** In a real-world scenario, always use strong, unique passwords!

Behind the scenes, Linux stores encrypted passwords in a secure file called `/etc/shadow`. This is more secure than storing them in the `/etc/passwd` file where anyone could see them.

## Part 4: Modifying User Properties

Linux allows us to change various settings for a user account after it's been created. Let's change `joker`'s home directory as an example.

```bash
sudo usermod -d /home/shiyanlou joker 
```

Here's what this does:
- `usermod` is the command to modify user account settings
- `-d /home/shiyanlou` specifies the new home directory
- `joker` is the user we're modifying

>**Note:** This command updates the home directory of the user joker to /home/shiyanlou. However, it does not move existing files from the old home directory to the new one. If you want to move the files, you should include the `-m` flag.

Let's verify the change:

```bash
sudo grep -w 'joker' /etc/passwd 
```

`w` is used to match the whole word, and `grep` is used to search for the word in the file. You should see that `joker`'s home directory has been updated in the output.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-3.png)

## Part 5: Changing User Shell

Another important setting we can modify is the user's default shell. The shell is the program that interprets and runs the commands you type in the terminal.

By default, the user `joker` is using `/bin/sh` as their shell. While `sh` (Bourne Shell) is a basic shell that's present on most Unix-like systems, `bash` (Bourne Again Shell) offers more features and is generally more user-friendly.

Let's change `joker`'s shell to `bash`.

```bash
sudo usermod -s /bin/bash joker 
```

Verify the change:

```bash
sudo grep -w 'joker' /etc/passwd 
```

You should see `/bin/bash` at the end of `joker`'s entry. This means `bash` is now `joker`'s default shell.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-4.png)

## Part 6: Adding User to a Group

In Linux, we use groups to organize users and manage permissions. One important group is the sudo group, which gives users administrative privileges. Let's add `joker` to the sudo group as an example.

```bash
sudo usermod -aG sudo joker 
```

Here's what this does:
- `usermod` is the command to modify user accounts
- `aG` means "append to Group" (add to a group without removing from other groups)
- `sudo` is the group we're adding the user to
- `joker` is the user we're modifying

To verify that `joker` is now in the sudo group, we can check the group membership of `joker`:

```bash
groups joker 
```

You should see `sudo` in the list of groups for `joker`.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-5.png)

### Why Would We Add a User to the `sudo` Group?

1. **System administration:** Users in the sudo group can perform system-wide administrative tasks.
2. **Software installation:** Sudo group members can install and update software packages.
3. **Configuration changes:** They can modify system configuration files.
4. **User management:** They can create, modify, or delete other user accounts.

### Why Add to the Sudo Group When We Can Use the `sudo` Command?

1. **Convenience:** Users in the sudo group can use sudo without needing to know the root password. They use their own password instead.
2. **Granular control:** System administrators can configure sudo to allow specific users to run only certain commands with superuser privileges.
3. **Accountability:** Unlike sharing the root password, sudo logs who ran what command, improving security and traceability.
4. **Security:** It's generally more secure to have named accounts with sudo access than to share the root password among multiple admins.

### Real-world scenarios

In a real-world scenario, you would typically add a user to the sudo group if:

- They are a system administrator or IT staff member who needs to perform regular maintenance tasks.
- They are a developer who needs to install specific software or make system changes for their work.
- They are a power user who needs elevated privileges for certain tasks, but you don't want to give them the root password.

>**Note:** Remember, adding a user to the sudo group gives them significant power over the system, so this should be done cautiously and only when necessary.

To see the effect of this change, we need to switch to the `joker` user and try a command that requires sudo privileges:

```bash
su - joker 
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-6.png)

We can see that we can login as `joker` but we are getting an error because the system attempted to change into `/home/shiyanlou` but failed because the directory does not exist. Additionally, the SSH agent is failing because it cannot create a symbolic link in a nonexistent directory.

Now, exit the `joker` user and switch back to the root user:

```bash
exit
```

Since `/home/shiyanlou/` does not exist, you need to create it:

```bash
sudo mkdir -p /home/shiyanlou
sudo chown joker:joker /home/shiyanlou
chmod 700 /home/shiyanlou
```

Also create the missing `.ssh` directory:

```bash
sudo mkdir -p /home/shiyanlou/.ssh
sudo chown joker:joker /home/shiyanlou/.ssh
chmod 700 /home/shiyanlou/.ssh
```

Now, let's try to switch to the `joker` user again:

```bash
su - joker 
```

This command switches from your current user to the `joker` user. Now, you should be able to switch to the `joker` user successfully without any errors.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-7.png)

Once logged in as `joker`, let's try to view a file that normally requires root privileges:

```bash
sudo cat /etc/shadow 
```

Enter `joker`'s password when prompted. You should be able to see the contents of the `/etc/shadow` file, which is usually only accessible to root. This confirms that joker now has sudo privileges.

After you're done, type `exit` to return to your original root user.

## Part 7: Locking and Unlocking User Accounts

Sometimes, you might need to temporarily disable a user account without deleting it.

Lock the joker account:

```bash
sudo passwd -l joker 
```

The `-l` option locks the password. This places a `!` in the password field of `/etc/shadow`, preventing password authentication.

Now, Let's try to login to the `joker` user:

```bash
login joker 
```

You'll be asked for a password. Enter the password you set for `joker` earlier.

You should see an `Login incorrect` message. This means the account is successfully locked.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-8.png)

To unlock the account, run:

```bash
sudo passwd -u joker 
```

The `-u` option unlocks the password.

Now, let's try to login to the `joker` user again:

```bash
login joker 
```

Enter the password when prompted. This time, you should be able to login to the `joker` user successfully.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-9.png)

Type `exit` to return to your original user account before continuing to the next step.

## Part 8: Deleting a User

Finally, let's learn how to delete a user. We'll delete the `bob` user we created earlier.

```bash
sudo userdel -r bob  
```

The `userdel` command deletes user accounts. The `-r` option removes the user's home directory and mail spool.

Verify that the user has been deleted:

```bash
sudo grep -w 'bob' /etc/passwd
sudo ls -ld /home/bob 
```

Both commands should return no results. This means the user and their home directory have been successfully removed.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/1bc572d6354bd0f165f066ab72b933a5a47457f7/Linux%20Labs/Lab%2003/images/image-10.png)

## Conclusion

Effective user account management ensures security and accessibility in a Linux system. By following these steps, administrators can efficiently create, modify, and remove users as needed while maintaining system integrity. Regularly auditing user accounts and permissions enhances overall security. You can now manage user accounts effectively in your Linux system.















































