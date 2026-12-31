%% DR-ANT: contraste independiente de la antena de 5.5 GHz. MODELO, NO MEDICION.
% Uso en MATLAB Online: subir este archivo, abrirlo y pulsar Run.
% Parte A (solo MATLAB): rehace los 4096 estados desde la matriz S y los campos de openEMS.
% Parte B (Antenna Toolbox): resuelve desde cero las siete varillas con otro simulador.
%   Usa plano de tierra infinito, por teoria de imagenes: cada varilla de 12.8 mm es un dipolo de 25.6 mm.
%   No incluye el disco finito, el faldon ni la placa: NO debe dar lo mismo que la parte A.
%   Se compara con NEC-2 resuelto para esa misma geometria.
% Archivo generado por genera_m.py: no editar los datos a mano.

close all;

%% Datos comunes
f0 = 5.5e9; c0 = 299792458; lambda = c0/f0;
radioAnillo = 13.6e-3; altura = 12.8e-3; radioVarilla = 0.45e-3;
% Cargas vistas por la varilla [ohm]: corto, 2.2 nH, 1.0 pF, todo apagado (interruptor de 13 ohm)
ZL = @ZL@;
estadoFijo = @FIJO@;    % seis varillas en 2.2 nH
estadoHaz  = @HAZ@;     % haz hacia 0 grados y nulo hacia 120 grados
phi = 0:5:355;
ang = [0 60 120 180];
[~, col] = ismember(ang, phi);
nombres = {'Reflexion (dB)','Ganancia 0 (dBi)','Ganancia 60 (dBi)','Ganancia 120 (dBi)','Ganancia 180 (dBi)'};
combos = zeros(4096, 6);
for j = 1:6
    combos(:, j) = mod(floor((0:4095)' / 4^(6-j)), 4) + 1;
end

%% Parte A: mismos datos de openEMS, cuentas nuevas
Sa = @S@;
Ga = @G@;
[gamA, ganA] = resolverEstados(Sa, Ga, ZL, 50, combos);
refA = @RO@;
totA = @TO@;
okA = informe('PARTE A: openEMS, cuentas rehechas', gamA, ganA, [estadoFijo estadoHaz], col, nombres, refA, totA, 0.1);

%% Parte B: Antenna Toolbox desde cero
hayToolbox = ~isempty(which('conformalArray')) && ~isempty(which('cylinder2strip'));
if ~hayToolbox
    warning('No se encontro Antenna Toolbox: se omite la parte B.');
else
    try
    fprintf('\nParte B: resolviendo siete varillas. Puede tardar unos minutos...\n');
    elem = cell(1, 7);
    for n = 1:7
        elem{n} = dipole('Length', 2*altura, 'Width', cylinder2strip(radioVarilla));
    end
    a6 = (0:5)' * pi/3;
    pos = [0 0 0; radioAnillo*cos(a6), radioAnillo*sin(a6), zeros(6, 1)];
    arreglo = conformalArray('Element', elem, 'ElementPosition', pos, 'Reference', 'feed');
    figure('Name', 'Geometria'); show(arreglo);

    % Un monopolo con 50 ohm equivale a su dipolo con 100 ohm
    sp = sparameters(arreglo, f0, 100);
    Sb = sp.Parameters(:, :, 1);

    % Campo de cada elemento en una esfera lejana
    R = 100 * lambda; dth = 5; dph = 10;
    thv = dth/2:dth:180-dth/2; phv = 0:dph:360-dph;
    [TH, PH] = ndgrid(thv, phv);
    ptsEsf = R * [sind(TH(:)').*cosd(PH(:)'); sind(TH(:)').*sind(PH(:)'); cosd(TH(:)')];
    ptsHor = R * [cosd(phi); sind(phi); zeros(size(phi))];
    peso = sqrt(sind(TH(:)') * deg2rad(dth) * deg2rad(dph) * R^2 / (2*376.730313));
    nEsf = size(ptsEsf, 2);
    M = zeros(3*nEsf, 7); Fh = zeros(7, numel(phi));
    for n = 1:7
        E = EHfields(arreglo, f0, [ptsEsf ptsHor], 'ElementNumber', n, 'Termination', 100);
        Eesf = E(:, 1:nEsf) .* peso;
        M(:, n) = Eesf(:);
        Fh(n, :) = E(3, nEsf+1:end);
        fprintf('  varilla %d de 7 lista\n', n);
    end

    % Escala y fase de cada campo por conservacion de energia: potencia radiada = I - S''*S
    P = M' * M;
    Q = eye(7) - Sb' * Sb;
    d = sqrt(real(diag(Q)) ./ real(diag(P)));
    for n = 2:7
        d(n) = d(n) * exp(1i * angle(Q(1, n) / P(1, n)));
    end
    errEnergia = norm(diag(conj(d)) * P * diag(d) - Q, 'fro') / norm(Q, 'fro');
    fprintf('  Error de conservacion de energia: %.3f (debe ser menor de 0.05)\n', errEnergia);

    % Ganancia por onda incidente de 1 W; el factor 2 es del plano de tierra
    Gb = (d .* Fh) * sqrt(2 * 4*pi * R^2 / (2*376.730313));
    [gamB, ganB] = resolverEstados(Sb, Gb, 2*ZL, 100, combos);
    refB = @RN@;
    totB = @TN@;
    okB = informe('PARTE B: Antenna Toolbox contra NEC-2, tierra infinita', gamB, ganB, [estadoFijo estadoHaz], col, nombres, refB, totB, 1.5);
    Snec = @SN@;
    fprintf('Diferencia maxima en la matriz S contra NEC-2: %.3f\n', max(abs(Sb(:) - Snec(:))));
    if errEnergia > 0.05
        okB = false;
        fprintf('La energia no cierra: no usar la parte B y enviar esta salida.\n');
    end
    catch err
        hayToolbox = false;
        fprintf('\nLa parte B fallo. Copiar y enviar este mensaje:\n%s\n', getReport(err, 'extended', 'hyperlinks', 'off'));
    end
end

%% Figuras
figure('Name', 'Patrones a horizonte');
dibujar(1, phi, ganA, estadoFijo, estadoHaz, 'A: openEMS, disco y faldon');
if hayToolbox
    dibujar(2, phi, ganB, estadoFijo, estadoHaz, 'B: Antenna Toolbox, tierra infinita');
end

%% Resumen
siNo = {'REVISAR', 'COINCIDE'};
fprintf('\n===== RESUMEN =====\nParte A: %s\n', siNo{okA + 1});
if hayToolbox
    fprintf('Parte B: %s\n', siNo{okB + 1});
else
    fprintf('Parte B: no se ejecuto.\n');
end

%% Funciones
function [gam, gan] = resolverEstados(S, G, ZL, Z0, combos)
% Cierra las seis varillas con sus cargas. a0 = 1 en la varilla central.
    r = (ZL - Z0) ./ (ZL + Z0);
    N = size(combos, 1);
    gam = zeros(N, 1); gan = zeros(N, size(G, 2));
    for k = 1:N
        D = diag(r(combos(k, :)));
        a = (eye(6) - D * S(2:7, 2:7)) \ (D * S(2:7, 1));
        gam(k) = abs(S(1, 1) + S(1, 2:7) * a);
        gan(k, :) = abs(G(1, :) + a.' * G(2:7, :)).^2;
    end
end

function ok = informe(titulo, gam, gan, est, col, nombres, ref, tot, tol)
    fprintf('\n%s\n', titulo);
    etiquetas = {'Antena fija', 'Haz a 0, nulo a 120'};
    ok = true;
    for e = 1:2
        v = [20*log10(gam(est(e))), 10*log10(gan(est(e), col))];
        fprintf(' %s\n', etiquetas{e});
        for q = 1:5
            dif = v(q) - ref(e, q);
            fprintf('   %-20s calculado %7.2f   esperado %7.2f   diferencia %6.2f\n', nombres{q}, v(q), ref(e, q), dif);
            % Un nulo profundo cambia mucho con poco: solo se exige que siga por debajo de -5 dBi
            if ref(e, q) < -5
                ok = ok && v(q) < -5 + tol;
            else
                ok = ok && abs(dif) <= tol;
            end
        end
    end
    buenos = gam < 0.5;
    fprintf(' Estados con reflexion menor de -6 dB: %d (esperado %d)\n', sum(buenos), tot(1));
    if any(buenos)
        fprintf(' Mejor ganancia entre ellos: %.2f dBi (esperado %.2f)\n', 10*log10(max(max(gan(buenos, :)))), tot(2));
    end
    fprintf(' Mejor ganancia de los 4096: %.2f dBi (esperado %.2f)\n', 10*log10(max(gan(:))), tot(3));
    ok = ok && abs(10*log10(max(gan(:))) - tot(3)) <= tol;
end

function dibujar(n, phi, gan, fijo, haz, titulo)
    subplot(1, 2, n, polaraxes);
    t = deg2rad([phi 360]);
    curva = @(k) max(10*log10(gan(k, [1:end 1])), -20);
    polarplot(t, curva(fijo), 'LineWidth', 1.5); hold on;
    polarplot(t, curva(haz), 'LineWidth', 2);
    rlim([-20 10]); title(titulo);
    legend('Antena fija', 'Haz a 0, nulo a 120', 'Location', 'southoutside');
end
