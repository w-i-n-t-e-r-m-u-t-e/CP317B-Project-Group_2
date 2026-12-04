package com.devtiro.task.domain.entity;

import jakarta.persistence.*;

import java.time.Instant;
import java.util.UUID;

/** A one-time link the owner texts to someone. Only a hash of the link's secret is stored. */
@Entity
@Table(name = "Invite")
public class Invite {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "Token_Hash", nullable = false, unique = true)
    private String tokenHash;

    @Column(name = "Label")
    private String label; // who it was for; only the owner sees it

    @Column(name = "Device_Id")
    private UUID deviceId; // set when the link is for a device already in the list

    @Column(name = "Created_At", nullable = false)
    private Instant createdAt;

    @Column(name = "Used_At")
    private Instant usedAt;

    public UUID getId() {return id;}

    public String getTokenHash() {return tokenHash;}

    public void setTokenHash(String tokenHash) {this.tokenHash = tokenHash;}

    public String getLabel() {return label;}

    public void setLabel(String label) {this.label = label;}

    public UUID getDeviceId() {return deviceId;}

    public void setDeviceId(UUID deviceId) {this.deviceId = deviceId;}

    public Instant getCreatedAt() {return createdAt;}

    public void setCreatedAt(Instant createdAt) {this.createdAt = createdAt;}

    public Instant getUsedAt() {return usedAt;}

    public void setUsedAt(Instant usedAt) {this.usedAt = usedAt;}
}
