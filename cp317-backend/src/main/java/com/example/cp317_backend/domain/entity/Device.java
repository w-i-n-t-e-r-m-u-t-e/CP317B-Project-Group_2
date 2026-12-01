package com.devtiro.task.domain.entity;

import jakarta.persistence.*;

import java.time.Instant;
import java.time.LocalDate;
import java.util.Objects;
import java.util.UUID;

import static org.springframework.data.jpa.domain.AbstractPersistable_.id;

@Entity
@Table(name = "Device")


public class Device {

    public Device(){

    }


    public Device(
            UUID id,
            String ip,
            String deviceName,
            DeviceStatus status,
            String deviceVersion,
            Instant created, // last updated is initially set to the date when device is added
            LocalDate updated
        ){

        this.id = id;
        this.ip = ip;
        this.deviceName = deviceName;
        this.status = status;
        this.deviceVersion = deviceVersion;
        this.created = created;
        this.lastUpdate = null;
    }

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "ID", updatable = false, nullable = false)
    private UUID id;


    @Column(name = "IP", updatable = true, nullable = false)
    private String ip;

    @Column(name = "Device_name", updatable = true, nullable = false)
    private String deviceName;

    @Enumerated(EnumType.STRING)
    @Column(name = "Device_Status", nullable = false)
    private DeviceStatus status;

    @Column(name = "Device_Version", updatable = true, length =1000)
    private String deviceVersion;

    @Column(name = "Device_Type")
    private String deviceType; // e.g. macOS or Windows; may be null

    @Column(name = "Trust")
    private String trust; // MINE, GUEST or UNKNOWN; null until the user has reviewed it

    @Column(name = "Mac")
    private String mac; // hardware address, used to recognise a device whose IP changed

    @Column(name = "Open_Ports")
    private String openPorts; // risky ports found, e.g. "21,23"; "" if none; null if never checked

    @Column(name = "Checked_On")
    private String checkedOn; // the day the user last checked this device for updates

    @Column(name = "Source")
    private String source; // "phone" or "computer" when the device joined through an invite

    @Column(name = "Token_Hash")
    private String tokenHash; // hash of the secret the device reports with; never sent out

    @Column(name = "Consented_At")
    private Instant consentedAt;

    @Column(name = "Last_Seen")
    private Instant lastSeen; // when the device last reported itself

    @Column(name = "Created", updatable = true, nullable = false)
    private Instant created;

    @Column(name = "Last_Update", updatable = true, nullable = true)
    private LocalDate lastUpdate;







    public UUID getId() {
        return id;
    }

    public void setId(UUID id) {
        this.id = id;
    }

    public String getIp() {
        return ip;
    }

    public void setIp(String ip) {
        this.ip = ip;
    }

    public String getDeviceName() {
        return deviceName;
    }

    public void setDeviceName(String deviceName) {
        this.deviceName = deviceName;
    }

    public DeviceStatus getStatus() {
        return status;
    }

    public void setStatus(DeviceStatus status) {
        this.status = status;
    }

    public String getDeviceVersion() {
        return deviceVersion;
    }

    public void setDeviceVersion(String deviceVersion) {
        this.deviceVersion = deviceVersion;
    }

    public String getDeviceType() {return deviceType;}

    public void setDeviceType(String deviceType) {this.deviceType = deviceType;}

    public String getTrust() {return trust;}

    public void setTrust(String trust) {this.trust = trust;}

    public String getMac() {return mac;}

    public void setMac(String mac) {this.mac = mac;}

    public String getOpenPorts() {return openPorts;}

    public void setOpenPorts(String openPorts) {this.openPorts = openPorts;}

    public String getCheckedOn() {return checkedOn;}

    public void setCheckedOn(String checkedOn) {this.checkedOn = checkedOn;}

    public String getSource() {return source;}

    public void setSource(String source) {this.source = source;}

    public String getTokenHash() {return tokenHash;}

    public void setTokenHash(String tokenHash) {this.tokenHash = tokenHash;}

    public Instant getConsentedAt() {return consentedAt;}

    public void setConsentedAt(Instant consentedAt) {this.consentedAt = consentedAt;}

    public Instant getLastSeen() {return lastSeen;}

    public void setLastSeen(Instant lastSeen) {this.lastSeen = lastSeen;}

    public Instant getCreated() {return created;}

    public void setCreated(Instant created) {this.created = created;}

    public LocalDate getLastUpdate() {
        return lastUpdate;
    }

    public void setLastUpdate(LocalDate lastUpdate) {this.lastUpdate = lastUpdate;}











}
