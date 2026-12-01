package com.devtiro.task.repository;

import com.devtiro.task.domain.entity.Device;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Repository
public interface DeviceRepository extends JpaRepository<Device, UUID> {

    List<Device> findByIpAndDeviceName(String ip, String deviceName);

    Optional<Device> findByTokenHash(String tokenHash);
}